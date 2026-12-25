# Model and effort

More effort pays only where the model has room for it.

| Model and task | Low | Medium (default) | High |
|---|---|---|---|
| Haiku 5.5, seven long tasks, 100k window | 94.8%, $0.12 | 87.4%, $0.21 | 88.7%, $0.39 |
| Sonnet 5.5, 72 tasks in large repositories | – | 47.2% solved, $0.11 | **57.4% solved**, $0.20 |
| Haiku 5.5, 15 kinds of small task | 94% solved, $0.02 | 97% solved, $0.06 | 100% solved, $0.09 |

The first row is the share of hidden tests passed; the others are tasks solved completely. In the first row, one run at medium and
one at high gave up. Without them medium is at about 94%, so the three levels are close together there. **Low effort did as well as medium in one
session, for less money**; small steps at low effort were not tested enough to say.

## What to use

- **Haiku 5.5, long tasks: medium**, because small steps were tested with it. High cost about twice as much and was not better: Haiku filled the small window with thinking.
- **Haiku 5.5, small tasks: low.** Every level passed nearly all of them.
- **Sonnet 5.5, fixes and features in a large repository: high.** This is the clearest gain of all setups: 10 points more
  solved tasks (95% range 5 to 16) for 1.8 times the price.
- **Then nothing on top.** High effort with a plan and a Stop hook solved as many tasks as high effort alone, at 3.2 times its price.

A larger model is the other way to buy quality: Opus 5.5 at default effort solved 61.1% of the same 72 tasks for $0.48 each (one run for
each task).

> [!TIP]
> Set the effort before you start. Changing it in the middle of a session makes the prompt cache useless, and the whole conversation is
> paid for again.

Sources: [results](results.md), and for the small tasks the
[agent patterns benchmark](https://github.com/phungmanhcuong/haiku-agent-patterns-benchmark), whose dollars are for one passed task.
