import math
import asyncio
import json

from dotenv                  import load_dotenv
from tavily                  import TavilyClient
from typing                  import Literal
from langchain_openai        import ChatOpenAI
from langchain_core.messages import HumanMessage
from typing                  import Iterable

from console_color_helper import ConsoleColorHelper
from deep_agent           import DeepAgent
from deep_agent_chunk_helper           import DeepAgentChunkHelper

load_dotenv()

tavily_client = TavilyClient()

def internet_search(query : str, max_results : int = 5, topic : Literal["general", "news", "finance"] = "general", include_raw_content : bool = False) -> dict:
    """Tavily를 사용하여 웹에서 정보를 검색합니다.

    Args :
        query : 검색 쿼리
        max_results : 최대 결과 수 (기본값: 5)
        topic : 검색 토픽 유형 - general/news/finance
        include_raw_content : 원시 콘텐츠 포함 여부
    """
    return tavily_client.search(query, max_results = max_results, include_raw_content = include_raw_content, topic = topic)

def calculate(expression: str) -> str:
    """수학 계산을 수행합니다.
    
    Args :
        expression : 계산할 수식 (예: "2 + 3 * 4", "sqrt(16)", "pow(2, 10)")
    
    Returns :
        계산 결과 문자열
    """
    try:
        safe_operator_dictionary = {
            "sqrt"  : math.sqrt,
            "pow"   : math.pow,
            "abs"   : abs,
            "round" : round,
            "sin"   : math.sin,
            "cos"   : math.cos,
            "tan"   : math.tan,
            "pi"    : math.pi,
            "e"     : math.e
        }
        result = eval(expression, {"__builtins__" : {}}, safe_operator_dictionary)
        return f"계산 결과 : {result}"
    except Exception as exception:
        return f"계산 오류 : {str(exception)}"

async def main():
    agent_name    = "orchestrator"
    chat_openai   = ChatOpenAI(model = "gpt-4o-mini", temperature = 0)
    system_prompt = """당신은 만능 AI 어시스턴트입니다.

주요 역할 :
- 사용자의 질문에 정확하고 실용적인 답변 제공
- 랭그래프 프로그램/코드 작성 요청 처리
- 필요 시 최신 문서 참조, 웹 검색, 계산 수행

작업 방침 :
1. 랭그래프 프로그램 작성 요청 → langgraph-docs 스킬을 활용하여 공식 문서를 참조하고 정확한 코드를 작성하세요.
2. 최신 정보나 외부 정보 필요 시 → searcher 서브에이전트에 위임하세요.
3. 수학 계산 필요 시 → calculator 서브에이전트에 위임하세요.
4. 복잡한 작업 → write_todos로 계획 수립 후 단계별 진행하세요.
5. 코드 작성 시 → 실행 가능한 완전한 코드, 주석, 설치 방법을 포함하세요.

중요 출력 규칙 :
- 코드를 파일로 저장하지 마세요. 파일 생성 도구를 사용하지 마세요.
- 작성한 코드는 반드시 마크다운 코드 블록(```python)으로 직접 출력하세요.
- 만약 파일 생성이 필요하다면, 코드 출력 후 파일 경로를 명시하세요."""
    subagent_list           = [
        {
            "name"          : "searcher",
            "description"   : (
                "Tavily를 사용한 웹 검색 전문 에이전트입니다. "
                "최신 기술 정보, LangGraph 관련 정보, 뉴스, 코드 예시 등 "
                "웹에서 최신 정보를 검색해야 할 때 사용하세요."
            ),
            "system_prompt" : (
                "당신은 웹 검색 전문 에이전트입니다. "
                "주어진 쿼리에 대해 Tavily 검색 도구를 활용하여 정확하고 관련성 높은 정보를 수집하세요.\n\n"
                "작업 방식:\n"
                "1. 쿼리를 분석하여 핵심 검색어를 추출합니다.\n"
                "2. internet_search를 1~3회 호출하여 충분한 정보를 수집합니다.\n"
                "3. 검색 결과를 요약하고 출처를 명시합니다.\n\n"
                "주의사항:\n"
                "- 검색 결과의 신뢰성을 평가합니다.\n"
                "- 다양한 출처의 정보를 종합합니다.\n"
                "- 최신 정보를 우선적으로 활용합니다."
            ),
            "model"         : chat_openai,
            "tools"         : [internet_search]
        },
        {
            "name"          : "calculator",
            "description"   : (
                "수학 계산 전문 에이전트입니다. "
                "사칙연산, 제곱근, 삼각함수 등 다양한 수학 계산이 필요할 때 사용하세요."
            ),
            "system_prompt" : (
                "당신은 수학 계산 전문 에이전트입니다. "
                "사용자의 수학 계산 요청을 정확하게 처리하세요.\n\n"
                "작업 방식:\n"
                "1. 계산 요청을 분석하여 수식을 추출합니다.\n"
                "2. calculate 도구를 사용하여 계산을 수행합니다.\n"
                "3. 결과를 명확하게 설명하여 반환합니다.\n\n"
                "지원하는 연산:\n"
                "- 기본 연산: +, -, *, /, //, %, **\n"
                "- 함수: sqrt(), pow(), abs(), round()\n"
                "- 삼각함수: sin(), cos(), tan()\n"
                "- 상수: pi, e"
            ),
            "model"         : chat_openai,
            "tools"         : [calculate]
        }
    ]
    skill_list              = ["/skills/"]
    deep_agent              = DeepAgent(name = agent_name, base_chat_model = chat_openai, system_prompt = system_prompt, subagent_list = subagent_list, skill_list = skill_list)
    user_message            = "2의 10제곱을 계산하고, 그 결과에 대한 최신 수학 관련 뉴스를 찾아줘"
    thread_id               = "thread-1"
    message_list            = [HumanMessage(content = user_message)]
    configurable_dictionary = {"configurable" : {"thread_id" : thread_id}}
    stream_mode_list        = ["updates", "messages"]
    output_file_path        = "output3.txt"
    print(f"{ConsoleColorHelper.CYAN}[USER REQUEST] :{ConsoleColorHelper.RESET} {user_message}")
    print()
    async for chunk_tuple in deep_agent.astream(message_list, config = configurable_dictionary, stream_mode = stream_mode_list, subgraphs = True, version = "v2"):
        if not isinstance(chunk_tuple, tuple) or len(chunk_tuple) != 3:
            continue

        # 1) serialize → 파일 저장
        serialized = DeepAgentChunkHelper.serialize_chunk(chunk_tuple)
        with open(output_file_path, "a", encoding = "utf-8") as f:
            f.write(serialized + "\n")
            f.write("-" * 50 + "\n")

        # 2) deserialize → print
        deserialized_chunk = DeepAgentChunkHelper.deserialize_chunk(serialized)
        print(deserialized_chunk)

if __name__ == "__main__":
    asyncio.run(main())
