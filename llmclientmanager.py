import os
# import autogen
from typing import Any, Dict
from autogen_ext.models.openai import AzureOpenAIChatCompletionClient, OpenAIChatCompletionClient
from autogen_ext.models.azure import AzureAIChatCompletionClient
from azure.core.credentials import AzureKeyCredential
from autogen_core.models import ModelFamily
from dotenv import load_dotenv
from langchain_openai import AzureChatOpenAI
from autogen_agentchat.agents import AssistantAgent

load_dotenv('dataagent.env')

class AgentClientManager:
    """Handles both LLM credentials, client creation, and automatic creation of autogen AssistantAgents."""

    def __init__(self):
        self.credentials = {
            "GPT4O": {
                "deployment_name": os.getenv("GPT4O_LLM_MODEL_DEPLOYMENT_NAME"),
                "model_name": os.getenv("GPT4O_LLM_MODEL_NAME"),
                "api_key": os.getenv("GPT4O_AZURE_OPENAI_API_KEY"),
                "api_base": os.getenv("GPT4O_AZURE_OPENAI_API_BASE"),
                "api_version": os.getenv("GPT4O_AZURE_OPENAI_API_VERSION"),
            },
            "GPT4O_MINI": {
                "deployment_name": os.getenv("GPT4O_MINI_LLM_MODEL_DEPLOYMENT_NAME"),
                "model_name": os.getenv("GPT4O_MINI_LLM_MODEL_NAME"),
                "api_key": os.getenv("GPT4O_MINI_AZURE_OPENAI_API_KEY"),
                "api_base": os.getenv("GPT4O_MINI_AZURE_OPENAI_API_BASE"),
                "api_version": os.getenv("GPT4O_MINI_AZURE_OPENAI_API_VERSION"),
            },
            "GPTO1": {
                "deployment_name": os.getenv("GPTO1_LLM_MODEL_DEPLOYMENT_NAME"),
                "model_name": os.getenv("GPTO1_MODEL_NAME"),
                "api_key": os.getenv("GPTO1_AZURE_OPENAI_API_KEY"),
                "api_base": os.getenv("GPTO1_AZURE_OPENAI_API_BASE"),
                "api_version": os.getenv("GPTO1_AZURE_OPENAI_API_VERSION"),
            },
            "GPT4_1_NANO": {
                "deployment_name": os.getenv("GPT4_1_NANO_LLM_MODEL_DEPLOYMENT_NAME"),
                "model_name": os.getenv("GPT4_1_NANO_MODEL_NAME"),
                "api_key": os.getenv("GPT4_1_AZURE_OPENAI_API_KEY"),
                "api_base": os.getenv("GPT4_1_AZURE_OPENAI_API_BASE"),
                "api_version": os.getenv("GPT4_1_AZURE_OPENAI_API_VERSION"),
            },
            "GPT4_1_MINI": {
                "deployment_name": os.getenv("GPT4_1_MINI_LLM_MODEL_DEPLOYMENT_NAME"),
                "model_name": os.getenv("GPT4_1_MINI_MODEL_NAME"),
                "api_key": os.getenv("GPT4_1_AZURE_OPENAI_API_KEY"),
                "api_base": os.getenv("GPT4_1_AZURE_OPENAI_API_BASE"),
                "api_version": os.getenv("GPT4_1_AZURE_OPENAI_API_VERSION"),
            },
            "GPT4_1": {
                "deployment_name": os.getenv("GPT4_1_LLM_MODEL_DEPLOYMENT_NAME"),
                "model_name": os.getenv("GPT4_1_MODEL_NAME"),
                "api_key": os.getenv("GPT4_1_AZURE_OPENAI_API_KEY"),
                "api_base": os.getenv("GPT4_1_AZURE_OPENAI_API_BASE"),
                "api_version": os.getenv("GPT4_1_AZURE_OPENAI_API_VERSION"),
            },
            "GPT4_5": {
                "deployment_name": os.getenv("GPT4_5_LLM_MODEL_DEPLOYMENT_NAME"),
                "model_name": os.getenv("GPT4_5_MODEL_NAME"),
                "api_key": os.getenv("GPT4_5_AZURE_OPENAI_API_KEY"),
                "api_base": os.getenv("GPT4_5_AZURE_OPENAI_API_BASE"),
                "api_version": os.getenv("GPT4_5_AZURE_OPENAI_API_VERSION"),
            },
            "GEMINI": {
                "model_name": os.getenv("GEMINI_MODEL_NAME"),
                "api_key": os.getenv("GEMINI_API_KEY"),
            },
            "DEEPSEEK": {
                "model_name": os.getenv("DEEPSEEK_MODEL"),
                "endpoint": os.getenv("DEEPSEEK_BASE_URL"),
                "api_key": os.getenv("DEEPSEEK_API_KEY"),
            },
        }

    def _normalize_model_name(self, llm_model_name: str) -> str:
        
        mapping = {
            "GPT-4o": "GPT4O",
            "GPT-4o-Mini": "GPT4O_MINI",
            "GPT-4.1": "GPT4_1",
            "GPT-4.1-Mini": "GPT4_1_MINI",
            "GPT-4.1-Nano": "GPT4_1_NANO",
            "GPT-4.5": "GPT4_5",
            "GPT-O1": "GPTO1",
            "Gemini": "GEMINI",
            "DeepSeek": "DEEPSEEK",
        }
        return mapping.get(llm_model_name, llm_model_name)

    def create_llm_client(self, llm_model_name: str):
        model_key = self._normalize_model_name(llm_model_name)
        creds = self.credentials.get(model_key)
        if not creds:
            raise ValueError(f"Unknown LLM model name create: {llm_model_name}")

        if model_key == "GPT4O":
            return AzureOpenAIChatCompletionClient(
                azure_deployment=creds["deployment_name"],
                model=creds["model_name"],
                api_version=creds["api_version"],
                azure_endpoint=creds["api_base"],
                api_key=creds["api_key"],
            )
        elif model_key == "GPT4_5":
            return AzureOpenAIChatCompletionClient(
                azure_deployment=creds["deployment_name"],
                model=creds["model_name"],
                api_version=creds["api_version"],
                azure_endpoint=creds["api_base"],
                api_key=creds["api_key"],
                model_info={
                    "json_output": True,
                    "function_calling": True,
                    "vision": False,
                    "family": ModelFamily.GPT_45,
                    "structured_output": True,
                },
            )
        elif model_key in ["GPT4_1", "GPT4_1_MINI", "GPT4_1_NANO"]:
            return AzureOpenAIChatCompletionClient(
                azure_deployment=creds["deployment_name"],
                model=creds["model_name"],
                api_version=creds["api_version"],
                azure_endpoint=creds["api_base"],
                api_key=creds["api_key"],
                model_info={
                    "json_output": True,
                    "function_calling": True,
                    "vision": False,
                    "family": ModelFamily.GPT_41,
                    "structured_output": True,
                },
            )
        elif model_key == "GPTO1":
            return AzureOpenAIChatCompletionClient(
                azure_deployment=creds["deployment_name"],
                model=creds["model_name"],
                api_version=creds["api_version"],
                azure_endpoint=creds["api_base"],
                api_key=creds["api_key"],
            )
        elif model_key == "GEMINI":
            return OpenAIChatCompletionClient(
                model=creds["model_name"],
                api_key=creds["api_key"],
                temperature=0.1,
            )
        elif model_key == "DEEPSEEK":
            return AzureAIChatCompletionClient(
                model=creds["model_name"],
                endpoint=creds["endpoint"],
                credential=AzureKeyCredential(creds["api_key"]),
                model_info={
                    "json_output": False,
                    "function_calling": False,
                    "vision": False,
                    "family": "unknown",
                    "structured_output": False,
                },
            )
        else:
            raise ValueError(f"Unsupported LLM model name: {llm_model_name}")

    def create_langchain_azure_llm(self, llm_model_name: str):
        model_key = self._normalize_model_name(llm_model_name)
        creds = self.credentials.get(model_key)
        if not creds:
            raise ValueError(f"Unknown LLM model name langchain: {llm_model_name}")

        return AzureChatOpenAI(
            model=creds["deployment_name"],
            api_version=creds["api_version"],
            api_key=creds["api_key"],
            azure_endpoint=creds["api_base"],
            temperature=0
        )

    # def _get_llm_config(self, llm_model_name: str, tools=None, human_tools=None) -> Dict[str, Any]:
    #     model_key = self._normalize_model_name(llm_model_name)
    #     creds = self.credentials.get(model_key)
    #     if not creds:
    #         raise ValueError(f"Unknown LLM model name: {llm_model_name}")

    #     config_list = [{
    #         "model": creds["deployment_name"],
    #         "api_key": creds["api_key"],
    #         "azure_endpoint": creds.get("api_base", ""),
    #         "api_type": "azure",
    #         "api_version": creds.get("api_version", "")
    #     }]

    #     llm_config = {"config_list": config_list, "temperature": 0.1, "timeout": 120, "stream": True}

    #     if tools:
    #         llm_config["functions"] = tools
    #     elif human_tools:
    #         llm_config["functions"] = human_tools

    #     return llm_config

    def get_client(self, llm_model_name: str):
        """Returns the LLM client for the specified model name."""
        try:
            if llm_model_name in self.credentials:
                return self.credentials[llm_model_name]
            else:
                raise ValueError(f"Unknown LLM model name getclient: {llm_model_name}")
        except Exception as e:
            print(f"Error getting LLM client for '{llm_model_name}': {str(e)}")
            raise e

    def create_agent(self, name: str, system_message: str, llm_model_name: str, description: str = "", tools=None,reflect_on_tool_use=True, **kwargs) -> AssistantAgent:
        model_client = self.create_llm_client(llm_model_name)
        return AssistantAgent(
            name=name,
            description=description,
            model_client=model_client,
            system_message=system_message,
            tools=tools,
            reflect_on_tool_use=reflect_on_tool_use,
            **kwargs
        )

    # def create_groupchat_manager(self, groupchat, llm_model_name: str, manager_system_message: str, tools=None, human_tools=None, **kwargs) -> autogen.GroupChatManager:
    #     llm_config = self._get_llm_config(llm_model_name, tools=tools, human_tools=human_tools)
    #     return autogen.GroupChatManager(
    #         groupchat=groupchat,
    #         llm_config=llm_config,
    #         system_message=manager_system_message,
    #         **kwargs
    #     )
