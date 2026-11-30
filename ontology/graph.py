import networkx as nx

def build_career_graph(company: str, role: str, activities: list[str], competencies: list[str]) -> nx.DiGraph:
    """Build a small evidence-oriented graph: Company -> Job -> Activity -> Competency."""
    graph=nx.DiGraph()
    graph.add_node(company,kind="company")
    graph.add_node(role,kind="job")
    graph.add_edge(company,role,relation="OFFERS_ROLE")
    for activity in activities:
        graph.add_node(activity,kind="activity")
        graph.add_edge(role,activity,relation="PERFORMS")
    for competency in competencies:
        graph.add_node(competency,kind="competency")
        for activity in activities:
            graph.add_edge(activity,competency,relation="REQUIRES")
    return graph

def graph_to_dot(graph: nx.DiGraph) -> str:
    lines=["digraph Career {",'rankdir="LR";','node [shape="box", style="rounded,filled", fillcolor="#EAF1F8"];']
    for node,data in graph.nodes(data=True):
        label=str(node).replace('"',"'")
        lines.append(f'"{label}" [label="{label}"];')
    for a,b,data in graph.edges(data=True):
        lines.append(f'"{a}" -> "{b}" [label="{data.get("relation","RELATED")}"];')
    lines.append("}")
    return "\n".join(lines)
