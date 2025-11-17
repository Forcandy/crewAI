"""
演示：Sequential Process 中的 Agent 也可以使用 Delegation Tools
"""

from crewai import Crew, Agent, Task, Process

# 创建三个agents
researcher = Agent(
    role="Senior Researcher",
    goal="Conduct thorough research on any topic",
    backstory="Expert researcher with deep knowledge in technology",
    allow_delegation=True,  # ← 关键：允许委托
    verbose=True
)

data_analyst = Agent(
    role="Data Analyst",
    goal="Analyze data and extract insights",
    backstory="Statistical expert skilled in data analysis",
    allow_delegation=False,  # 不允许委托
    verbose=True
)

writer = Agent(
    role="Content Writer",
    goal="Write engaging and informative content",
    backstory="Professional writer with technical expertise",
    allow_delegation=True,  # ← 允许委托
    verbose=True
)

# 创建任务
task1 = Task(
    description="""
    Research the latest trends in AI for 2024.

    If you need help analyzing any statistical data you find,
    you can ask the Data Analyst for assistance.

    Focus on GPT-4, image generation, and autonomous agents.
    """,
    expected_output="A comprehensive research summary with key findings",
    agent=researcher  # ← 手动指定researcher执行此任务
)

task2 = Task(
    description="""
    Based on the research findings, write a 500-word article
    about AI trends in 2024.

    If you need clarification on any technical details,
    you can ask the Senior Researcher.
    """,
    expected_output="A well-written 500-word article",
    agent=writer  # ← 手动指定writer执行此任务
)

# 使用Sequential模式
crew = Crew(
    agents=[researcher, data_analyst, writer],
    tasks=[task1, task2],
    process=Process.sequential,  # ← Sequential 模式
    verbose=True
)

print("=" * 80)
print("Sequential Process with Delegation Enabled")
print("=" * 80)
print("\n✓ Researcher (allow_delegation=True) 可以委托给:")
print("  - Data Analyst")
print("  - Content Writer")
print("\n✓ Writer (allow_delegation=True) 可以委托给:")
print("  - Senior Researcher")
print("  - Data Analyst")
print("\n✗ Data Analyst (allow_delegation=False) 不能委托给任何人")
print("=" * 80)

# 模拟执行（实际执行会调用LLM）
# result = crew.kickoff()

# 执行过程中可能发生：
# 1. Researcher执行task1时，可能会：
#    - 使用 DelegateWorkTool 委托 Data Analyst 分析数据
#    - 使用 AskQuestionTool 向 Writer 询问写作角度
#
# 2. Writer执行task2时，可能会：
#    - 使用 AskQuestionTool 向 Researcher 澄清技术细节
#    - 不能委托给自己

print("\n预期的工具注入情况：")
print("-" * 80)
print("Task 1 (Researcher):")
print("  - Delegate work to coworker")
print("  - Ask question to coworker")
print("  - 可委托对象: Data Analyst, Content Writer")
print()
print("Task 2 (Writer):")
print("  - Delegate work to coworker")
print("  - Ask question to coworker")
print("  - 可委托对象: Senior Researcher, Data Analyst")
print("=" * 80)
