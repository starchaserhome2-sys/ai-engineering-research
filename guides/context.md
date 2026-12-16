# Context engineering · Three retrieval paths

In [Lightning F](../sessions/lightning-f.md), the participant used seven individual reads on L3-01. A listing occupied turn 2. Searches on turns 9 and 10 reached the request ceiling without an edit.

| File | Observed turn | Source bytes |
| --- | --- | --- |
| [docs/assignment.md](../implementation/relay/states/start/docs/assignment.md) | 1 | 9,468 |
| [relay/queue.py](../implementation/relay/states/start/relay/queue.py) | 3 | 647 |
| [relay/notifications.py](../implementation/relay/states/start/relay/notifications.py) | 4 | 270 |
| [relay/service.py](../implementation/relay/states/start/relay/service.py) | 5 | 1,931 |
| [relay/storage.py](../implementation/relay/states/start/relay/storage.py) | 6 | 4,364 |
| [relay/timeline.py](../implementation/relay/states/start/relay/timeline.py) | 7 | 352 |
| [tests/test_repair.py](../implementation/relay/states/start/tests/test_repair.py) | 8 | 649 |

## Keep the task fixed

| Path | Delivery | Included source | Limit |
| --- | --- | --- | --- |
| Individual reads · observed | Assignment, queue, notifications, service, storage, timeline and repair tests, each in a separate read | 7 files · 17,681 bytes | A legitimate inspection consumed most of the ten exchanges. |
| Two groups · illustrative | First the assignment, queue, service and repair tests. Then notifications, storage and timeline. | 7 files · 17,681 bytes | Fewer round trips. The same file content still needs to be interpreted. |
| Map and focus · illustrative | Supply the assignment, an index and a focused selection of queue, service and repair tests. Leave three files retrievable. | 4 files · 12,695 bytes | A map can hide a dependency. Check whether the display and storage matter before editing. |

The byte counts cover only the named UTF-8 files. They exclude instructions, indexes, messages and repeated transmission. No model token savings or improvement in engineering outcomes can be inferred from the two illustrations.

[Why context matters](../chapters/07.md) · [Source indexing](../implementation/relay/field/studio_source.py) · [Grouped context test](../implementation/relay/tests/test_studio.py#L105)

[Explore the interactive version](https://ntshembho-mhlongo.stunningcalf2.chatgpt.site/#lab-context)

[Research index](../README.md)
