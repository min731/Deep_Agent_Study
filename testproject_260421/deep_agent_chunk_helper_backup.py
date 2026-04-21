import json

from typing import Any
from typing import Dict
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
        message_dictionary = {
            "type"    : message.__class__.__name__,
            "content" : message.content
        }
        if hasattr(message, "id") and message.id:
            message_dictionary["id"] = message.id
        if hasattr(message, "additional_kwargs") and message.additional_kwargs:
            message_dictionary["additional_kwargs"] = message.additional_kwargs
        if hasattr(message, "response_metadata") and message.response_metadata:
            message_dictionary["response_metadata"] = message.response_metadata
        if hasattr(message, "tool_calls") and message.tool_calls:
            message_dictionary["tool_calls"] = [
                {
                    "name" : tool_call.get("name"),
                    "args" : tool_call.get("args"),
                    "id"   : tool_call.get("id"),
                    "type" : tool_call.get("type", "tool_call")
                }
                for tool_call in message.tool_calls
            ]
        if hasattr(message, "tool_call_chunks") and message.tool_call_chunks:
            message_dictionary["tool_call_chunks"] = [
                {
                    "name"  : tool_call_chunk.get("name"),
                    "args"  : tool_call_chunk.get("args"),
                    "id"    : tool_call_chunk.get("id"),
                    "index" : tool_call_chunk.get("index"),
                    "type"  : tool_call_chunk.get("type", "tool_call_chunk")
                }
                for tool_call_chunk in message.tool_call_chunks
            ]
        if hasattr(message, "invalid_tool_calls") and message.invalid_tool_calls:
            message_dictionary["invalid_tool_calls"] = [
                {
                    "name"  : invalid_tool_call.get("name"),
                    "args"  : invalid_tool_call.get("args"),
                    "id"    : invalid_tool_call.get("id"),
                    "error" : invalid_tool_call.get("error")
                }
                for invalid_tool_call in message.invalid_tool_calls
            ]
        if hasattr(message, "usage_metadata") and message.usage_metadata:
            message_dictionary["usage_metadata"] = dict(message.usage_metadata)
        if hasattr(message, "chunk_position") and message.chunk_position:
            message_dictionary["chunk_position"] = message.chunk_position
        if hasattr(message, "tool_call_id") and message.tool_call_id:
            message_dictionary["tool_call_id"] = message.tool_call_id
        if hasattr(message, "name") and message.name:
            message_dictionary["name"] = message.name
        return message_dictionary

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
        message_chunk, metadata            = data_tuple
        message_dictionary                 = DeepAgentChunkHelper.serialize_message(message_chunk)
        event_dictionary                   = {
            "namespace"     : list(namespace),
            "stream_type"   : stream_type,
            "is_subgraph"   : len(namespace) > 0,
            "agent"         : metadata.get('lc_agent_name'),
            "step"          : metadata.get('langgraph_step'),
            "node"          : metadata.get('langgraph_node'),
            "checkpoint_ns" : metadata.get('checkpoint_ns'),
            "message"       : message_dictionary
        }
        if "ls_provider" in metadata:
            event_dictionary["provider"] = metadata["ls_provider"]
        if "ls_model_name" in metadata:
            event_dictionary["model"] = metadata["ls_model_name"]
        return json.dumps(event_dictionary, ensure_ascii = False)

    @staticmethod
    def serialize_updates_chunk(chunk_tuple : Tuple[tuple, str, dict]) -> str:
        namespace, stream_type, data_dictionary = chunk_tuple
        serialized_update_dictionary            = DeepAgentChunkHelper.serialize_update_dictionary(data_dictionary)
        event_dictionary                        = {
            "namespace"   : list(namespace),
            "stream_type" : stream_type,
            "is_subgraph" : len(namespace) > 0,
            "updates"     : serialized_update_dictionary
        }
        return json.dumps(event_dictionary, ensure_ascii = False)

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
