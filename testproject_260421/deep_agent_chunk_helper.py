import json

from typing import Any
from typing import Dict
from typing import List
from typing import Tuple

class DeepAgentChunkHelper:
    @staticmethod
    def is_overwrite_object(object : Any) -> bool:
        return (hasattr(object, "__class__") and "Overwrite" in object.__class__.__name__)

    @staticmethod
    def extract_overwrite_value(object : Any) -> Any:
        if DeepAgentChunkHelper.is_overwrite_object(object):
            return object.value
        return object

    @staticmethod
    def serialize_message(message : Any) -> Dict[str, Any]:
        if hasattr(message, 'model_dump'):
            return message.model_dump(exclude_none = True)
        elif hasattr(message, 'dict'):
            return message.dict(exclude_none = True)
        else:
            return {
                "type"    : message.__class__.__name__,
                "content" : getattr(message, 'content', str(message))
            }

    @staticmethod
    def serialize_value(value : Any) -> Any:
        if value is None:
            return None
        if isinstance(value, list):
            return [DeepAgentChunkHelper.serialize_value(item) for item in value]
        elif isinstance(value, dict):
            return {key2 : DeepAgentChunkHelper.serialize_value(value2) for key2, value2 in value.items()}
        elif hasattr(value, "__class__") and "Message" in value.__class__.__name__:
            return DeepAgentChunkHelper.serialize_message(value)
        elif DeepAgentChunkHelper.is_overwrite_object(value):
            return DeepAgentChunkHelper.serialize_overwrite(value)
        elif isinstance(value, (str, int, float, bool)):
            return value
        else:
            return str(value)

    @staticmethod
    def serialize_overwrite(object : Any) -> Dict[str, Any]:
        if DeepAgentChunkHelper.is_overwrite_object(object):
            return {
                "_type" : "overwrite",
                "value" : DeepAgentChunkHelper.serialize_value(object.value)
            }
        else:
            return DeepAgentChunkHelper.serialize_value(object)

    @staticmethod
    def serialize_update_dictionary(update_dictionary : Dict[str, Any]) -> Dict[str, Any]:
        result_dictionary = {}
        for key, value in update_dictionary.items():
            if isinstance(value, dict):
                result_dictionary[key] = DeepAgentChunkHelper.serialize_update_dictionary(value)
            elif DeepAgentChunkHelper.is_overwrite_object(value):
                result_dictionary[key] = DeepAgentChunkHelper.serialize_overwrite(value)
            elif isinstance(value, list):
                result_dictionary[key] = [DeepAgentChunkHelper.serialize_value(item) for item in value]
            elif hasattr(value, "__class__") and "Message" in value.__class__.__name__:
                result_dictionary[key] = DeepAgentChunkHelper.serialize_message(value)
            else:
                result_dictionary[key] = value
        return result_dictionary

    @staticmethod
    def serialize_message_chunk(chunk_tuple : Tuple[tuple, str, tuple]) -> str:
        namespace, stream_type, data_tuple = chunk_tuple
        message_chunk, metadata_dictionary = data_tuple
        message_dictionary                 = DeepAgentChunkHelper.serialize_message(message_chunk)
        event_data                         = [
            list(namespace),
            stream_type,
            [
                message_dictionary,
                metadata_dictionary
            ]
        ]
        return json.dumps(event_data, ensure_ascii = False)

    @staticmethod
    def serialize_updates_chunk(chunk_tuple : Tuple[tuple, str, dict]) -> str:
        namespace, stream_type, data_dictionary = chunk_tuple
        serialized_update_dictionary            = DeepAgentChunkHelper.serialize_update_dictionary(data_dictionary)
        event_data                              = [
            list(namespace),
            stream_type,
            [
                serialized_update_dictionary
            ]
        ]
        return json.dumps(event_data, ensure_ascii = False)

    @staticmethod
    def serialize_chunk(chunk_tuple : Tuple[tuple, str, Any]) -> str:
        if not isinstance(chunk_tuple, tuple) or len(chunk_tuple) != 3:
            raise ValueError("chunk_tuple must be a 3-element tuple : (namespace, stream_type, data)")
        namespace, stream_type, data = chunk_tuple
        if stream_type == "messages":
            return DeepAgentChunkHelper.serialize_message_chunk(chunk_tuple)
        elif stream_type == "updates":
            return DeepAgentChunkHelper.serialize_updates_chunk(chunk_tuple)
        else:
            event_dictionary = {
                "namespace"   : list(namespace),
                "stream_type" : stream_type,
                "is_subgraph" : len(namespace) > 0,
                "data"        : str(data)
            }
            return json.dumps(event_dictionary, ensure_ascii = False)

    @staticmethod
    def chunk_to_dict(chunk_tuple : Tuple[tuple, str, Any]) -> Dict[str, Any]:
        if not isinstance(chunk_tuple, tuple) or len(chunk_tuple) != 3:
            raise ValueError("chunk_tuple must be a 3-element tuple : (namespace, stream_type, data)")
        namespace, stream_type, data_tuple = chunk_tuple
        result_dictionary                  = {
            "namespace"   : list(namespace),
            "stream_type" : stream_type,
            "is_subgraph" : len(namespace) > 0,
        }
        if stream_type == "messages":
            message_chunk, metadata_dictionary = data_tuple
            result_dictionary["message" ] = DeepAgentChunkHelper.serialize_message(message_chunk)
            result_dictionary["metadata"] = {
                "agent"         : metadata_dictionary.get("lc_agent_name" ),
                "step"          : metadata_dictionary.get("langgraph_step"),
                "node"          : metadata_dictionary.get("langgraph_node"),
                "checkpoint_ns" : metadata_dictionary.get("checkpoint_ns" )
            }
        elif stream_type == "updates":
            result_dictionary["updates"] = DeepAgentChunkHelper.serialize_update_dictionary(data_tuple)
        else:
            result_dictionary["data"] = str(data_tuple)
        return result_dictionary

    @staticmethod
    def deserialize_chunk(serialized_str : str) -> Dict[str, Any]:
        """
        serialize_chunk 포맷
          - messages : [namespace_list, "messages", [message_dict, metadata_dict]]
          - updates  : [namespace_list, "updates",  [update_dict]]
          - 기타     : {"namespace": [...], "stream_type": ..., "data": ...}  (dict 포맷)
        """
        serialized_str = serialized_str.strip()
        try:
            serialized_parsed = json.loads(serialized_str)
        except json.JSONDecodeError as e:
            raise ValueError(f"JSON 파싱 실패: {e}\n원본 라인: {serialized_str[:200]}")

        # ── list 포맷 : [namespace_list, stream_type, data_list]
        if isinstance(serialized_parsed, list):
            if len(serialized_parsed) != 3:
                raise ValueError(f"list 포맷은 요소가 3개여야 합니다. 실제: {len(serialized_parsed)}")

            namespace_list, stream_type, data_list = serialized_parsed

            if stream_type == "messages":
                if not isinstance(data_list, list) or len(data_list) != 2:
                    raise ValueError(f"messages 청크의 data_list 포맷이 잘못되었습니다: {data_list}")
                message_dict, metadata_dict = data_list
                return {"namespace" : namespace_list, "stream_type" : stream_type, "message" : message_dict, "metadata" : metadata_dict}

            elif stream_type == "updates":
                if not isinstance(data_list, list) or len(data_list) != 1:
                    raise ValueError(f"updates 청크의 data_list 포맷이 잘못되었습니다: {data_list}")
                return {"namespace" : namespace_list, "stream_type" : stream_type, "data" : data_list[0]}

            else:
                return {"namespace" : namespace_list, "stream_type" : stream_type, "data" : data_list}

        # ── dict 포맷
        elif isinstance(serialized_parsed, dict):
            namespace   = serialized_parsed.get("namespace",   [])
            stream_type = serialized_parsed.get("stream_type", "unknown")
            data        = serialized_parsed.get("data",        None)
            return {"namespace" : namespace, "stream_type" : stream_type, "data" : data}
