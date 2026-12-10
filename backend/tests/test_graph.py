from app.graphs.base import build_base_graph


def test_base_graph_runs():
    graph = build_base_graph()
    result = graph.invoke({"query": "hello"})
    assert result["stage"] == "done"
    assert result["answer"].startswith("echo:")
