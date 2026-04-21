import os

from langchain_core.language_models import BaseChatModel
from typing                         import Optional
from typing                         import List
from typing                         import Dict
from typing                         import Any
from langgraph.checkpoint.memory    import MemorySaver
from deepagents                     import create_deep_agent
from typing                         import AsyncIterator
from langchain_core.messages        import BaseMessage
from deepagents.backends.utils      import create_file_data

class DeepAgent:
    def __init__(self, name : str, base_chat_model : BaseChatModel, system_prompt : Optional[str], subagent_list : Optional[List[Dict[str, Any]]] = None, skill_list: Optional[List[str]] = None, check_pointer : Optional[MemorySaver] = None, skill_file_dictionary : Optional[Dict[str, Any]] = None):
        self.name                  = name
        self.base_chat_model       = base_chat_model
        self.system_prompt         = system_prompt
        self.subagent_list         = subagent_list or []
        self.skill_list            = skill_list or []
        self.check_pointer         = check_pointer or MemorySaver()
        self.skill_file_dictionary = skill_file_dictionary or {}
        self.compiled_state_graph  = create_deep_agent(
            model         = self.base_chat_model,
            system_prompt = self.system_prompt,
            subagents     = self.subagent_list,
            skills        = self.skill_list,
            checkpointer  = self.check_pointer,
            name          = self.name
        )
    
    async def astream(self, message_list : List[BaseMessage], thread_id : str = "default-thread", stream_mode : Optional[List[str]] = None, subgraphs : bool = True, **keyword_argument_dictionary) -> AsyncIterator:
        input_state_dictionary = {
            "messages" : message_list,
            "files"    : self.skill_file_dictionary
        }
        configurable_dictionary = {
            "configurable" : {"thread_id": thread_id},
            **keyword_argument_dictionary
        }
        if stream_mode is None:
            stream_mode = ["updates", "messages"]
        async for chunk in self.compiled_state_graph.astream(input_state_dictionary, config = configurable_dictionary, stream_mode = stream_mode, subgraphs = subgraphs):
            yield chunk
    
    async def ainvoke(self, message_list : List[BaseMessage], thread_id : str = "default-thread", **keyword_argument_dictionary) -> Dict[str, Any]:
        input_state_dictionary = {
            "messages" : message_list,
            "files"    : self.skill_file_dictionary
        }
        configurable_dictionary = {
            "configurable" : {"thread_id" : thread_id},
            **keyword_argument_dictionary
        }
        response_dictionary = await self.compiled_state_graph.ainvoke(input_state_dictionary, config = configurable_dictionary)
        return response_dictionary
    
    @staticmethod
    def load_skill_file(skill_path : str, encoding : str = "utf-8") -> Dict[str, Any]:
        if not os.path.exists(skill_path):
            raise FileNotFoundError(f"FILE NOT FOUND : {skill_path}")
        with open(skill_path, "r", encoding = encoding) as text_io_wrapper:
            content = text_io_wrapper.read()
        file_name = os.path.basename(skill_path)
        return {f"/skills/{file_name}" : create_file_data(content)}
    
    @staticmethod
    def load_skill_directory(skill_directory_path : str, encoding : str = "utf-8") -> Dict[str, Any]:
        if not os.path.isdir(skill_directory_path):
            raise NotADirectoryError(f"DIRECTORY NOT FOUND : {skill_directory_path}")
        skill_file_dictionary = {}
        for directory_path, subdirectory_list, file_name_list in os.walk(skill_directory_path):
            for file_name in file_name_list:
                if file_name.endswith(".md"):
                    file_path = os.path.join(directory_path, file_name)
                    with open(file_path, "r", encoding=encoding) as text_io_wrapper:
                        content = text_io_wrapper.read()
                    relative_file_path         = os.path.relpath(file_path, skill_directory_path)
                    key                        = f"/skills/{relative_file_path}".replace("\\", "/")
                    skill_file_dictionary[key] = create_file_data(content)
        return skill_file_dictionary
