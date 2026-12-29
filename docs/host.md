# Questie tracker host contract

NEXT! for Questie 1.0.0 registers `jacknine.next.questie` for `tracker:questie` with NextConnectAPI 1.0. The optional host is the full Questie addon. QuestieDB alone provides no tracker.

**Client preview** · WoW Forever, Classic Era, TBC Anniversary, Mists Classic. The [manifest](../tools/product.json) pins the tested interface numbers. Verify the host in game before release.

The Vanilla, TBC, Mists and Forever TOCs all load the tracker. Verify scrolling, row recycling and scaling with the tracker enabled.

## Source pin

Checked [Questie/Questie 12.22.0](https://github.com/Questie/Questie/tree/4375f4d92fd2db4dee054a405e7bbacddce66195) at commit `4375f4d92fd2db4dee054a405e7bbacddce66195`. Its `Questie_Forever.toc` declares interface 16001. The plugin probes the required methods at runtime. Compatibility with other builds remains unverified. No Questie code or assets ship here.

These are Questie implementation details that may change independently of Connect. Recheck them when updating the pin.

| Upstream source | Assumption |
| --- | --- |
| `Modules/Libs/QuestieLoader.lua` and `Modules/QuestieInit.lua` | `QuestieLoader:ImportModule(name)` can return an incomplete module. Tracker initialization runs in stage 3 and can yield. |
| `Modules/Tracker/QuestieTracker.lua` | A slash toggle changes `Questie.db.profile.trackerEnabled` and calls `Update`. Settings enable/disable can reload the UI. `UpdateFormatting` can run separately. |
| `Modules/Tracker/LinePool/TrackerLinePool.lua` | `GetHighestIndex()` and `GetLine(index)` are dot calls. The pool holds up to 250 lines. `ResetLinesForChange`, `HideUnusedLines` and `RefreshHighlight` signal rebuilds. |
| `Modules/Tracker/LinePool/TrackerLine.lua` and `LineBuilder.lua` | Title lines use `mode == "quest"`, `Quest.Id` and a visible `expandQuest` control. `SetQuest` also sets `expandQuest.questId`. Recipes can share the title mode. |
| `Modules/Tracker/TrackerQuestFrame.lua` | `TrackedQuestsScrollFrame` owns `TrackedQuestsScrollChildFrame`. The latter contains pooled lines, including clipped ones. |
| `Modules/Tracker/TrackerBaseFrame.lua` | `Questie_BaseFrame` sets `isMoving` and `isSizing`. Native sizing can stop and restart every 120 ms during one gesture. |

## Activation and redraws

Connect gates host access by compatibility, login and the user's plugin choice. A missing pool or incomplete import reports `WAITING_UPSTREAM`. Connect retries waiting plugins on world entry. If the tracker module already exists, its next redraw can also request a readiness check with the registration handle. A usable pool may start empty or with the tracker switched off. In both cases the adapter stays active, publishes no rows and listens for a redraw. A host that never exposes the required methods or emits another signal needs a manual retry or reload.

Each host object has one set of script hooks and secure post-hooks. The hooks dispatch only for currently observed objects. A retry reuses them. The plugin releases its context and stops sampling on disable. A queued layout recheck and a drag callback belong to their original activation.

The first line or anchor position or size change synchronizes immediately. Further point and size changes share one zero-delay recheck. Questie's final redraw synchronizes immediately even while that check is pending. So do row assignments, visibility, scale, scroll and container changes. An intervening click revalidates the live slot. Vertical scroll needs no timer.

A single ordinary frame listens for UI scale changes and combat entry. Its `OnUpdate` is attached only for a drag or resize and removed on release, cancellation, hide, replacement, disable or combat. Connect requests new rows after combat.

## Row geometry and safety

- Each scan examines at most 250 pool slots and publishes at most 32 visible titles. Each `rowId` identifies a pool slot. The adapter keeps frame references private. It rechecks the slot, quest, expand control, clipping and geometry before Core can use an action.
- The account setting `offset` is an integer from −240 through 240 and defaults to 35. A positive offset moves the compass left. In UIParent units, the center is `(expandLeft - 1 - offset) * scale - size / 2` horizontally. Connect adds one to the greater of the line and expand-control levels.
- The vertical center includes only scroll motion still missing from the child geometry. The full square must fit between the vertical limits of the screen, viewport and outer frame. A flush first title allows Questie's one-unit top inset. A tolerance of 0.001 UIParent units covers fractional scroll rounding. The older flat layout uses a 22-unit icon only when there is no evidence of a scroll container.
- Core owns protected buttons, actions, tooltips, focus and combat hiding. An invalid or hidden row is omitted. Failed reads leave no usable partial identities and propagate to Connect's layout error handling.

## Verification and limits

Run `python -m pytest -q tests` with pytest and Lupa. The isolated Lua 5.1 fixture in `tests/test_tracker.py` exports `HOST_LUA` for joint tests. Run it after the WoW stubs, then call `Q.install(questID)`. The starting center is (76, 350) at unit scale. Set `Q.view.offset` and fire `Q.view:Fire("OnVerticalScroll", offset)` to test immediate scrolling.

The source check also exercised the pinned Questie loader and line pool in Lua 5.1 with simulated frames and dependencies. Initialization took six coroutine resumes for 250 lines. Eight reset and redraw cycles produced eight fresh quest bindings. A further 1,000 idle frames caused no synchronization calls. In the isolated 100-slot regression test, 25 anchor moves plus 50 size notifications cost one synchronous scan and one trailing scan. A click between them read one additional slot. The paired Core and Connect harness checks action and focus behavior separately.

The WoWHated Forever index lacks a global function list and a full CVar registry. The matching Blizzard UI source uses `hooksecurefunc` and `ScrollFrameTemplate`. The linter flags the drag-only `OnUpdate` assignments for performance review. These checks do not establish live rendering, CPU cost or taint safety. Before release, test the pinned host in Forever with wheel and scrollbar input, intermediate drag and resize positions, UI scaling, collapsed and recycled titles, hover and both clicks, combat interruption, toggle and reload. Check the taint log and profile idle and active layouts.
