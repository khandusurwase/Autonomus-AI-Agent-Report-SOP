from langchain_openai import ChatOpenAI
from langchain_core.prompts import ChatPromptTemplate
from langgraph.graph import StateGraph, END
from .config import settings
from .state import (
    AgentState, GuardrailCheck, TaskList, DocumentContent, 
    ReflectionReport,
)
from .compiler import DocxCompiler

llm = ChatOpenAI(model=settings.DEFAULT_MODEL, openai_api_key=settings.OPENAI_API_KEY, temperature=0.2)


async def guardrail_node(state: AgentState) -> dict:
    prompt = ChatPromptTemplate.from_messages([
        ("system", "Verify payload structures against legal/ethical enterprise software architectures."),
        ("user", "{input}")
    ])
    structured_llm = llm.with_structured_output(GuardrailCheck)
    chain = prompt | structured_llm
    
    res: GuardrailCheck = await chain.ainvoke({"input": state["raw_request"]})
    
    if not res.is_safe:
        return {"status": "Failed", "message": f"Guardrail Violation Exception: {res.reason}"}
    
    return {"refined_intent": res.refined_intent, "message": "Guardrail passed. Analyzing intent..."}

async def planning_node(state: AgentState) -> dict:
    if state.get("status") == "Failed":
        return {}
        
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a lead technical manager. Break down document production parameters into sequential tasks."),
        ("user", "Deconstruct workflow target: {intent}")
    ])
    structured_llm = llm.with_structured_output(TaskList)
    chain = prompt | structured_llm
    
    res: TaskList = await chain.ainvoke({"intent": state["refined_intent"]})
    tasks_dict = [task.model_dump() for task in res.tasks]
    
    return {"tasks": tasks_dict, "status": "Executing", "message": "Planning complete. Advancing to generation loops."}

async def generation_node(state: AgentState) -> dict:
    if state.get("status") == "Failed":
        return {}
        
    current_attempts = state.get("reflection_attempts", 0) + 1
    
    updated_tasks = []
    for t in state["tasks"]:
        t["status"] = "Executed"
        updated_tasks.append(t)
        
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are an expert technical director. Produce deep, exhaustive documentation body payloads. Critiques to fix: {critique}"),
        ("user", "Generate target data: {intent}")
    ])
    structured_llm = llm.with_structured_output(DocumentContent)
    chain = prompt | structured_llm
    
    res: DocumentContent = await chain.ainvoke({
        "intent": state["refined_intent"],
        "critique": state.get("critique_logs", "None. First attempt.")
    })
    
    return {
        "document_data": res.model_dump(),
        "tasks": updated_tasks,
        "reflection_attempts": current_attempts,
        "message": f"Draft iteration {current_attempts} compiled. Routing to quality evaluation checks..."
    }

async def reflection_node(state: AgentState) -> dict:
    if state.get("status") == "Failed":
        return {}
        
    prompt = ChatPromptTemplate.from_messages([
        ("system", "You are a critical quality control auditor. Assert is_satisfactory to false if quality or depth lacks depth."),
        ("user", "Target Intent: {intent}\n\nPayload Draft:\n{payload}")
    ])
    structured_llm = llm.with_structured_output(ReflectionReport)
    chain = prompt | structured_llm
    
    res: ReflectionReport = await chain.ainvoke({
        "intent": state["refined_intent"],
        "payload": str(state["document_data"])
    })
    
    if res.is_satisfactory:
        return {"status": "PassedReview", "message": "Quality checks approved. Proceeding to asset export channels."}
    
    return {
        "status": "Executing", 
        "critique_logs": f"Critique: {res.critique}. Actions: {', '.join(res.suggestions)}",
        "message": f"Review failed. Loop remediation triggered."
    }

async def compiler_node(state: AgentState) -> dict:
    if state.get("status") == "Failed":
        return {}
        
    
    content_obj = DocumentContent(**state["document_data"])
    DocxCompiler.compile(content_obj, state["output_filepath"])
    
    return {"status": "Completed", "message": "Document generated and stored successfully."}


def check_reflection_router(state: AgentState) -> str:
    if state["status"] == "Failed":
        return "end"
    if state["status"] == "PassedReview":
        return "compile"
    if state["reflection_attempts"] >= state["max_attempts"]:
        return "compile"  
    return "generate"

def check_guardrail_router(state: AgentState) -> str:
    if state["status"] == "Failed":
        return "end"
    return "plan"


workflow = StateGraph(AgentState)

workflow.add_node("guardrail", guardrail_node)
workflow.add_node("plan", planning_node)
workflow.add_node("generate", generation_node)
workflow.add_node("reflection", reflection_node)
workflow.add_node("compile", compiler_node)

workflow.set_entry_point("guardrail")

workflow.add_conditional_edges(
    "guardrail",
    check_guardrail_router,
    {"end": END, "plan": "plan"}
)
workflow.add_edge("plan", "generate")
workflow.add_edge("generate", "reflection")

workflow.add_conditional_edges(
    "reflection",
    check_reflection_router,
    {"generate": "generate", "compile": "compile", "end": END}
)
workflow.add_edge("compile", END)

agent_graph = workflow.compile()