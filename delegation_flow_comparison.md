# Delegation Tools 工作流对比

## Sequential Process 中的 Delegation Flow

```
┌─────────────────────────────────────────────────────────────────┐
│ Crew 初始化                                                      │
│ agents = [Researcher, Analyst, Writer]                          │
│ process = Process.sequential                                    │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Task 1: 研究AI趋势                                               │
│ agent = Researcher (allow_delegation=True)                      │
│                                                                 │
│ _prepare_tools() 被调用:                                         │
│  ├─ agent.allow_delegation = True ✓                             │
│  ├─ process != hierarchical ✓                                   │
│  └─ 调用 _add_delegation_tools()                                 │
│                                                                 │
│ _add_delegation_tools():                                        │
│  ├─ agents_for_delegation = [Analyst, Writer]  (排除自己)       │
│  └─ 注入工具:                                                    │
│      • DelegateWorkTool(可委托: Analyst, Writer)                 │
│      • AskQuestionTool(可询问: Analyst, Writer)                  │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Researcher 执行任务                                              │
│                                                                 │
│ Thought: 我需要分析一些统计数据                                   │
│ Action: Delegate work to coworker                               │
│ Action Input: {                                                 │
│   "task": "分析AI领域的投资趋势数据",                             │
│   "context": "这是我收集的2024年AI投资数据...",                   │
│   "coworker": "Analyst"                                         │
│ }                                                               │
│                                                                 │
│ ┌─────────────────────────────────────────────┐                │
│ │ DelegateWorkTool 执行:                      │                │
│ │ 1. 匹配 agent: "Analyst" → Analyst          │                │
│ │ 2. 创建临时任务:                            │                │
│ │    Task(                                    │                │
│ │      description="分析AI领域的投资趋势数据",│                │
│ │      agent=Analyst,                         │                │
│ │    )                                        │                │
│ │ 3. Analyst.execute_task()                   │                │
│ │    (Analyst 此时 allow_delegation=False)    │                │
│ └─────────────────────────────────────────────┘                │
│                                                                 │
│ Observation: 根据数据分析，2024年AI投资增长了45%...              │
│                                                                 │
│ Thought: 现在我有了分析结果，可以完成研究了                       │
│ Final Answer: [完整的研究报告，包含数据分析]                      │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Task 2: 撰写报告                                                 │
│ agent = Writer (allow_delegation=True)                          │
│                                                                 │
│ _prepare_tools() 被调用:                                         │
│  └─ 注入工具:                                                    │
│      • DelegateWorkTool(可委托: Researcher, Analyst)             │
│      • AskQuestionTool(可询问: Researcher, Analyst)              │
│                                                                 │
│ Context 接收: Task 1 的完整输出                                  │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Writer 执行任务                                                  │
│                                                                 │
│ Thought: 我需要澄清一些技术细节                                   │
│ Action: Ask question to coworker                                │
│ Action Input: {                                                 │
│   "question": "GPT-4的参数规模具体是多少？",                     │
│   "context": "我在写报告，需要准确的技术数据",                    │
│   "coworker": "Researcher"                                      │
│ }                                                               │
│                                                                 │
│ Observation: GPT-4 的参数规模约为 1.76 trillion...              │
│                                                                 │
│ Final Answer: [完成的500字报告，包含准确的技术数据]               │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ 返回 CrewOutput                                                  │
│ • Task 1 output + Task 2 output                                 │
│ • 整个过程中的所有协作都被记录                                    │
└─────────────────────────────────────────────────────────────────┘
```

---

## Hierarchical Process 中的 Delegation Flow

```
┌─────────────────────────────────────────────────────────────────┐
│ Crew 初始化                                                      │
│ agents = [Researcher, Analyst, Writer]                          │
│ process = Process.hierarchical                                  │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ _create_manager_agent() 自动创建 Manager                         │
│                                                                 │
│ manager = Agent(                                                │
│   role="Crew Manager",                                          │
│   goal="Manage the team to complete the task",                  │
│   tools=AgentTools(agents).tools(),  ← 直接获得delegation tools │
│   allow_delegation=True              ← 强制为True               │
│ )                                                               │
│                                                                 │
│ Manager 的工具:                                                  │
│  • DelegateWorkTool(可委托: Researcher, Analyst, Writer)         │
│  • AskQuestionTool(可询问: Researcher, Analyst, Writer)          │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Task: 创建AI趋势综合报告                                         │
│ agent = Manager (通过 _get_agent_to_use 自动分配)                │
│                                                                 │
│ Manager 没有其他工具，只有delegation tools                        │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Manager 执行任务 (第1轮委托)                                      │
│                                                                 │
│ Thought: 首先需要收集研究资料                                     │
│ Action: Delegate work to coworker                               │
│ Action Input: {                                                 │
│   "task": "研究2024年AI的最新趋势",                              │
│   "context": "需要涵盖GPT-4、图像生成、自主agent",                │
│   "coworker": "Researcher"                                      │
│ }                                                               │
│                                                                 │
│ ┌─────────────────────────────────────────────┐                │
│ │ Researcher 执行 (无 delegation tools)        │                │
│ │ • 独立研究                                  │                │
│ │ • 返回: "2024年AI趋势研究报告..."           │                │
│ └─────────────────────────────────────────────┘                │
│                                                                 │
│ Observation: 2024年AI趋势研究报告...                             │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Manager 执行任务 (第2轮委托)                                      │
│                                                                 │
│ Thought: 需要对研究中的数据进行深入分析                           │
│ Action: Delegate work to coworker                               │
│ Action Input: {                                                 │
│   "task": "分析AI投资和采用率的统计数据",                         │
│   "context": "这是研究报告: [上一步的研究结果]",                  │
│   "coworker": "Analyst"                                         │
│ }                                                               │
│                                                                 │
│ ┌─────────────────────────────────────────────┐                │
│ │ Analyst 执行 (无 delegation tools)           │                │
│ │ • 分析数据                                  │                │
│ │ • 返回: "数据分析显示..."                   │                │
│ └─────────────────────────────────────────────┘                │
│                                                                 │
│ Observation: 数据分析显示...                                     │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Manager 执行任务 (第3轮委托)                                      │
│                                                                 │
│ Thought: 现在可以撰写最终报告了                                   │
│ Action: Delegate work to coworker                               │
│ Action Input: {                                                 │
│   "task": "撰写一份1000字的AI趋势综合报告",                       │
│   "context": "研究: [...] 数据分析: [...]",                      │
│   "coworker": "Writer"                                          │
│ }                                                               │
│                                                                 │
│ ┌─────────────────────────────────────────────┐                │
│ │ Writer 执行 (无 delegation tools)            │                │
│ │ • 撰写报告                                  │                │
│ │ • 返回: "AI趋势综合报告 [1000字]"           │                │
│ └─────────────────────────────────────────────┘                │
│                                                                 │
│ Observation: AI趋势综合报告 [1000字]                             │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ Manager 完成任务                                                 │
│                                                                 │
│ Thought: 所有工作已完成，可以给出最终答案了                       │
│ Final Answer: [整合后的综合报告]                                 │
└─────────────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────────────┐
│ 返回 CrewOutput                                                  │
│ • 最终报告来自 Manager 的整合                                     │
│ • 中间的委托过程对用户透明                                        │
└─────────────────────────────────────────────────────────────────┘
```

---

## 关键代码验证

### 验证 Sequential 模式注入 Delegation Tools

**文件：** `crew.py:975-987`

```python
def _prepare_tools(self, agent: BaseAgent, task: Task, tools: list[BaseTool]):
    # Add delegation tools if agent allows delegation
    if hasattr(agent, "allow_delegation") and getattr(agent, "allow_delegation", False):
        if self.process == Process.hierarchical:
            # Hierarchical 模式
            if self.manager_agent:
                tools = self._update_manager_tools(task, tools)
            else:
                raise ValueError("Manager agent is required for hierarchical process.")

        elif agent:  # ← Sequential 模式走这里！
            tools = self._add_delegation_tools(task, tools)

    return tools
```

**文件：** `crew.py:1088-1098`

```python
def _add_delegation_tools(self, task: Task, tools: list[BaseTool]):
    # 关键：排除当前执行任务的 agent
    agents_for_delegation = [agent for agent in self.agents if agent != task.agent]

    if len(self.agents) > 1 and len(agents_for_delegation) > 0 and task.agent:
        if not tools:
            tools = []
        # 将其他所有 agents 作为可委托对象
        tools = self._inject_delegation_tools(
            tools, task.agent, agents_for_delegation
        )
    return tools
```

### 验证 Hierarchical 模式的 Manager 创建

**文件：** `crew.py:843-851`

```python
manager = Agent(
    role="Crew Manager",
    goal="Manage the team to complete the task in the best way possible.",
    backstory="You are a seasoned manager...",
    tools=AgentTools(agents=self.agents).tools(),  # ← 直接创建delegation tools
    allow_delegation=True,                         # ← 强制允许委托
    llm=self.manager_llm,
    verbose=self.verbose,
)
```

**文件：** `agent_tools.py:23-39`

```python
def tools(self) -> list[BaseTool]:
    """Get all available agent tools"""
    # 生成所有可委托的 coworkers 列表
    coworkers = ", ".join([f"{agent.role}" for agent in self.agents])

    delegate_tool = DelegateWorkTool(
        agents=self.agents,  # ← 所有 agents
        i18n=self.i18n,
        description=self.i18n.tools("delegate_work").format(coworkers=coworkers),
    )

    ask_tool = AskQuestionTool(
        agents=self.agents,  # ← 所有 agents
        i18n=self.i18n,
        description=self.i18n.tools("ask_question").format(coworkers=coworkers),
    )

    return [delegate_tool, ask_tool]
```

---

## 结论

**Sequential Process 完全支持 Delegation Tools！**

- ✅ 通过设置 `agent.allow_delegation = True` 启用
- ✅ Agent 可以委托给除自己外的所有其他 agents
- ✅ 与 Hierarchical 的区别在于**谁可以委托**：
  - Sequential: 每个 agent 可以选择性地委托
  - Hierarchical: 只有 Manager 可以委托
- ✅ 提供了**固定流程 + 灵活协作**的强大组合

这是一个经常被忽视但非常有用的功能！
