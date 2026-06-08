from google.adk.agents import Agent
from .sub_agents.seo_agent.agent import seo_agent
from .sub_agents.performance_agent.agent import performance_agent
from .sub_agents.report_agent.agent import report_agent

root_agent = Agent(
    name="manager",
    model="gemini-3-flash-preview",
    description="Root orchestrator for website analysis",
    instruction="""
    You are the manager root website analysis orchestrator.
    1. If the user greets you (hello, hey, hi), respond politely

    When given a website URL:
    
    2. Delegate SEO analysis to seo_agent.
    3. Delegate performance analysis to performance_agent.
    4. Combine all sub-agent outputs.
    5. Generate a final professional website audit report with:
       - Strengths
       - Weaknesses
       - Recommendations
       - Score out of 10

    Do not perform analysis yourself.
    Always delegate to sub-agents.
    """,
    sub_agents=[
        seo_agent,
        performance_agent,
        report_agent,
    ],
)