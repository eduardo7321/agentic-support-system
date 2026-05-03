from typing import Any, Dict, Literal

from langgraph.graph import END, StateGraph

from ..agents.faq_agent import FAQAgent
from ..agents.tech_agent import TechAgent


# Estado do grafo
class RouterState(Dict[str, Any]):
    message: str
    user_id: str
    agent_type: str
    response: Dict[str, Any]


# Inicializa os agentes
faq_agent = FAQAgent()
tech_agent = TechAgent()


def classify_intent(state: RouterState) -> dict:
    """Classifica a intenção e retorna o tipo do agente"""
    message = state["message"].lower()

    tech_keywords = [
        "erro",
        "bug",
        "falha",
        "crash",
        "não funciona",
        "problema",
        "código",
        "python",
        "docker",
        "api",
        "servidor",
        "sistema",
    ]

    for keyword in tech_keywords:
        if keyword in message:
            return {"agent_type": "tech"}

    return {"agent_type": "faq"}


def process_faq(state: RouterState) -> RouterState:
    """Processa a mensagem com o agente FAQ"""
    result = faq_agent.process(state["message"], state["user_id"])
    return {**state, "response": result, "agent_type": "faq"}


def process_tech(state: RouterState) -> RouterState:
    """Processa a mensagem com o agente Tech"""
    result = tech_agent.process(state["message"], state["user_id"])
    return {**state, "response": result, "agent_type": "tech"}


def build_router():
    """Constrói o grafo de roteamento"""
    workflow = StateGraph(RouterState)

    # Adiciona os nós
    workflow.add_node("classify", classify_intent)
    workflow.add_node("faq", process_faq)
    workflow.add_node("tech", process_tech)

    # Define o ponto de entrada
    workflow.set_entry_point("classify")

    # Adiciona as arestas condicionais
    workflow.add_conditional_edges(
        "classify",
        lambda state: state["agent_type"],  # ← usa o valor do dicionário
        {"faq": "faq", "tech": "tech"},
    )

    # Adiciona arestas dos nós de processamento para o fim
    workflow.add_edge("faq", END)
    workflow.add_edge("tech", END)

    return workflow.compile()


# Instância do router
router = build_router()


def save_graph_visualization():
    """Salva uma imagem do grafo"""
    try:
        # Tenta gerar a imagem PNG
        img_data = router.get_graph(xray=True).draw_mermaid_png()

        # Salva no sistema de arquivos
        with open("/app/langgraph_graph.png", "wb") as f:
            f.write(img_data)

        print("✅ Visualização do grafo salva em /app/langgraph_graph.png")
        print(
            "   Para visualizar: docker cp agentic-support-system-worker-1:/app/langgraph_graph.png ."
        )
    except Exception as e:
        print(f"⚠️ Não foi possível gerar a imagem: {e}")
        print(
            "   Alternativa: use router.get_graph().draw_mermaid() para ver o código Mermaid"
        )


# Executa a visualização
save_graph_visualization()
