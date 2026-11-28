# Castle Siege 代码导览与答辩图

游戏有两条清楚的路径。界面把输入交给战斗规则，规则把事件交回界面。电脑也通过同一套战斗规则做出行动。

## 代码架构图

```mermaid
flowchart LR
    P["鼠标 / 键盘"] --> G["main.py · Game<br/>界面、输入、画面更新"]
    G --> S["setup_choices.py<br/>选队、瞄准模式、布防选择"]
    S --> C["castle.py<br/>布防验证、掩体 HP 与维修"]
    G --> R["animation.py / reflex_aim.py<br/>跑动与摆动状态"]
    G --> B["battle.py · Battle<br/>回合、发射、碰撞与胜负"]
    B --> H["characters.py<br/>六职业、技能、HP 与经验"]
    B --> C
    G --> A["ai.py · AIController<br/>模拟候选行动并选招"]
    A --> B
    B -->|事件| G
    G --> F["battle_feedback.py<br/>战报文案、落点、上一炮"]
    G --> D["drawing.py / sound.py<br/>画图和播放音效"]
```

| 想讲的内容 | 从哪里看 | 一句话说明 |
|---|---|---|
| 谁负责把游戏跑起来？ | `main.py → main(), Game` | 主循环读取输入、推进一帧、重画屏幕。 |
| 选队配置和正在打的对局有什么区别？ | `setup_choices.py → TeamSelection, CoverSetup` | 菜单保存选择，每次开战都从这些选择创建一个新的 Battle。 |
| 炮弹和回合由谁管？ | `battle.py → Battle.perform_action(), update(), _end_attack()` | 规则处理整次攻击，所有炮弹结束后才算经验和切换回合。 |
| 六个职业怎样体现 OOP？ | `characters.py → Character, use_special()` | 角色共享属性和基础行为，每个子类提供不同的技能实现。 |
| AI 怎么选招？ | `ai.py → AIController.choose(), imagine()` | 在战斗副本里试招，根据结果评分，再通过正式接口执行。 |
| 屏幕上怎么知道发生了什么？ | `main.py → Game.show_event()`、`battle_feedback.py` | 界面消费事件，绘制特效并生成战报，不重新计算伤害。 |

## 一次开火的流程图

```mermaid
flowchart TD
    A["玩家攻击 / AI 选中射击"] --> B["main.py 建立 PendingShot<br/>记录角度、火力、角色"]
    B --> C["animation.py 角色跑向炮台"]
    C --> D["到达炮台，Battle.perform_action"]
    D --> E["Battle.update 推进炮弹<br/>齐射并行；空爆在顶点分裂"]
    E --> F{"全部炮弹都结算了吗？"}
    F -->|还在飞| E
    F -->|是| G["一次攻击结算<br/>经验、胜负或换人"]
    E -->|爆炸 / 分裂事件| H["Game.show_event<br/>特效、战报和上一炮"]
    G -->|回合 / 结束事件| H
    G --> I["下一队可以操作，或显示结算"]
```

角色跑回与炮弹飞行可以重叠。炮弹先结束时，界面等角色归位再开放输入。

## 菜单和对局流程

```mermaid
flowchart LR
    A["主菜单 · 选队"] --> B["布防"]
    A --> C["试炮场"]
    C -->|Back / Esc| A
    B --> D["正式对局"]
    D -->|Esc / R| E["暂停"]
    E -->|Continue| D
    E -->|Restart| D
    E -->|Main Menu| A
    D -->|结束| F["结算"]
    F -->|Rematch| D
    F -->|Change teams / Esc| A
```

暂停用现有的一处状态冻结整局。返回菜单时，跑动、炮弹和待处理 AI 决策都被丢弃，下一局仍可使用当前的选队、布防、难度与瞄准模式。

## 答辩口述稿

> 我们把规则和画面分开。玩家点击攻击时，界面记录当时的角度和火力，角色跑到炮台后才把这次行动交给 Battle。普通攻击有一枚炮弹，三连发和空爆有多枚，但都属于同一次行动。Battle 每帧推进炮弹并处理碰撞，最后一枚结束才切换回合。爆炸、伤害和换人以事件交回界面，界面负责画特效和战报。AI 在战斗副本里试招，最终也调用同一个行动接口。这样我们可以不用打开窗口就测试规则。
