# Sequential vs Hierarchical：Delegation Tools 对比

## 1. Sequential Process 的 Delegation

### 配置方式
```python
crew = Crew(
    agents=[researcher, analyst, writer],
    tasks=[task1, task2, task3],
    process=Process.sequential
)
```

### Delegation 注入逻辑
**代码路径：** `crew.py:1088-1098 (_add_delegation_tools)`

```python
def _add_delegation_tools(self, task: Task, tools: list[BaseTool]):
    # 关键：排除自己，其他都可以委托
    agents_for_delegation = [agent for agent in self.agents if agent != task.agent]

    if len(self.agents) > 1 and len(agents_for_delegation) > 0 and task.agent:
        tools = self._inject_delegation_tools(
            tools, task.agent, agents_for_delegation
        )
    return tools
```

### 特点

#### ✅ 支持的场景
- **每个 agent 可以委托给其他 agents**（需要设置 `allow_delegation=True`）
- **手动控制哪些 agent 可以委托**（通过 `allow_delegation` 参数）
- **任务顺序固定，但执行可以灵活**（通过委托）

#### 📋 执行流程示例

```
Task 1: 研究AI趋势 (agent=Researcher, allow_delegation=True)
  ↓
  Researcher 可以委托给: [Analyst, Writer]
  ├─ 可能委托给 Analyst 进行数据分析
  └─ 可能询问 Writer 关于写作建议
  ↓
  返回 Task 1 结果
  ↓
Task 2: 撰写报告 (agent=Writer, allow_delegation=True)
  ↓
  Writer 可以委托给: [Researcher, Analyst]
  ├─ 可能询问 Researcher 澄清技术细节
  └─ 可能委托给 Analyst 验证数据
  ↓
  返回 Task 2 结果
  ↓
Task 3: 数据分析 (agent=Analyst, allow_delegation=False)
  ↓
  Analyst 没有 delegation tools
  独立完成任务
  ↓
  返回 Task 3 结果
```

#### 🎯 适用场景
- **固定工作流，但需要灵活协作**
- **某些关键步骤需要跨角色合作**
- **想要明确控制谁可以委托**

---

## 2. Hierarchical Process 的 Delegation

### 配置方式
```python
crew = Crew(
    agents=[researcher, analyst, writer],
    tasks=[task1],  # 只需要一个高级任务
    process=Process.hierarchical,
    manager_llm="gpt-4"
)
```

### Delegation 注入逻辑
**代码路径：** `crew.py:1121-1131 (_update_manager_tools)`

```python
def _update_manager_tools(self, task: Task, tools: list[BaseTool]):
    if self.manager_agent:
        if task.agent:
            # Manager委托给特定的task.agent
            tools = self._inject_delegation_tools(tools, task.agent, [task.agent])
        else:
            # Manager可以委托给所有agents
            tools = self._inject_delegation_tools(
                tools, self.manager_agent, self.agents
            )
    return tools
```

### Manager Agent 的创建
**代码路径：** `crew.py:843-851`

```python
manager = Agent(
    role="Crew Manager",
    goal="Manage the team to complete the task in the best way possible.",
    backstory="You are a seasoned manager...",
    tools=AgentTools(agents=self.agents).tools(),  # ← 直接获得所有agents的delegation tools
    allow_delegation=True,  # ← 强制为True
    llm=self.manager_llm,
)
```

### 特点

#### ✅ 支持的场景
- **Manager 完全控制任务分配**
- **动态决定谁做什么**
- **Agent 不能相互委托**（只有 Manager 可以委托）

#### 📋 执行流程示例

```
Task: 创建AI趋势报告
  ↓
Manager Agent (可以委托给: [Researcher, Analyst, Writer])
  ↓
  决策: 先让 Researcher 研究
  ├─ Delegate to Researcher: "Research AI trends"
  │    ↓
  │    Researcher 执行（没有 delegation tools）
  │    ↓
  │    返回研究结果给 Manager
  ↓
  决策: 让 Analyst 分析数据
  ├─ Delegate to Analyst: "Analyze the research data"
  │    ↓
  │    Analyst 执行（没有 delegation tools）
  │    ↓
  │    返回分析结果给 Manager
  ↓
  决策: 让 Writer 撰写报告
  ├─ Delegate to Writer: "Write a report based on analysis"
  │    ↓
  │    Writer 执行（没有 delegation tools）
  │    ↓
  │    返回报告给 Manager
  ↓
Manager 汇总并返回最终结果
```

#### 🎯 适用场景
- **复杂任务需要智能分解**
- **不确定最佳执行顺序**
- **希望 AI 自主决策工作流**

---

## 3. 核心区别对比表

| 特性 | Sequential + Delegation | Hierarchical |
|------|------------------------|--------------|
| **任务顺序** | 固定（手动指定） | 动态（Manager决定） |
| **Agent间委托** | ✅ 每个agent可以委托给其他agent | ❌ 只有Manager可以委托 |
| **控制粒度** | 精细（每个agent单独配置） | 粗粒度（Manager统一管理） |
| **任务定义** | 每个任务需要指定agent | 任务不需要指定agent |
| **适合场景** | 固定流程 + 灵活协作 | 动态流程 + 智能编排 |
| **allow_delegation** | 可选（按agent配置） | Manager强制为True |
| **delegation对象** | 除自己外的所有agents | 所有agents（Manager视角） |

---

## 4. 代码示例对比

### Sequential 模式示例

```python
# 手动指定每个任务的agent，部分agent允许委托
researcher = Agent(role="Researcher", allow_delegation=True)
writer = Agent(role="Writer", allow_delegation=True)
analyst = Agent(role="Analyst", allow_delegation=False)

task1 = Task(
    description="Research AI trends",
    agent=researcher  # ← 必须指定
)

task2 = Task(
    description="Write report",
    agent=writer  # ← 必须指定
)

crew = Crew(
    agents=[researcher, writer, analyst],
    tasks=[task1, task2],
    process=Process.sequential
)

# 执行时：
# - Researcher 可以委托给 Writer 或 Analyst
# - Writer 可以委托给 Researcher 或 Analyst
# - Analyst 不能委托
```

### Hierarchical 模式示例

```python
# 不需要为agent配置allow_delegation
researcher = Agent(role="Researcher")
writer = Agent(role="Writer")
analyst = Agent(role="Analyst")

task = Task(
    description="Create comprehensive AI trends report",
    # ← 不指定agent，Manager会决定
)

crew = Crew(
    agents=[researcher, writer, analyst],
    tasks=[task],
    process=Process.hierarchical,
    manager_llm="gpt-4"
)

# 执行时：
# - Manager 自动创建，可以委托给任何agent
# - Researcher, Writer, Analyst 都不能委托
# - Manager 决定谁执行什么、执行顺序
```

---

## 5. 工具描述对比

### Sequential 模式 - Researcher 看到的工具

```
Tool: Delegate work to coworker
Description: Delegate a specific task to one of the following coworkers: Writer, Analyst
The input should be the coworker, the task you want them to do, and ALL necessary context...
```

**可委托对象：** Writer, Analyst（不包括自己）

### Sequential 模式 - Writer 看到的工具

```
Tool: Delegate work to coworker
Description: Delegate a specific task to one of the following coworkers: Researcher, Analyst
The input should be the coworker, the task you want them to do, and ALL necessary context...
```

**可委托对象：** Researcher, Analyst（不包括自己）

### Hierarchical 模式 - Manager 看到的工具

```
Tool: Delegate work to coworker
Description: Delegate a specific task to one of the following coworkers: Researcher, Writer, Analyst
The input should be the coworker, the task you want them to do, and ALL necessary context...
```

**可委托对象：** Researcher, Writer, Analyst（所有agents）

---

## 6. 总结

**Sequential Process 的 Delegation 能力常被忽视，但它非常强大！**

- ✅ **误解：** "Sequential 必须严格按顺序，不能协作"
- ✅ **真相：** "Sequential 可以固定流程框架，同时允许灵活的跨角色协作"

**最佳实践建议：**

1. **使用 Sequential + Delegation 当：**
   - 你知道大致的工作流程顺序
   - 希望在特定步骤允许跨角色协作
   - 需要精细控制哪些 agent 可以委托

2. **使用 Hierarchical 当：**
   - 任务复杂，最佳执行路径不明确
   - 希望 AI 自主决策工作流
   - 需要动态任务分解和编排

3. **混合策略：**
   ```python
   # 关键步骤允许委托
   critical_agent = Agent(role="Lead", allow_delegation=True)

   # 辅助步骤不允许委托
   support_agent = Agent(role="Support", allow_delegation=False)
   ```
