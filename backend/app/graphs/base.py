from typing import Literal, TypedDict

from langgraph.graph import END, START, StateGraph


class BaseState(TypedDict, total=False):
    query: str
    answer: str
    stage: Literal["start", "done"]


def node_start(state: BaseState) -> dict:
    return {"stage": "start", "answer": f"echo: {state.get('query', '')}"}


def node_finish(state: BaseState) -> dict:
    return {"stage": "done"}


def build_base_graph():
    g = StateGraph(BaseState)
    g.add_node("start", node_start)
    g.add_node("finish", node_finish)
    g.add_edge(START, "start")
    g.add_edge("start", "finish")
    g.add_edge("finish", END)
    return g.compile()
