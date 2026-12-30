<h1 align="center">
  <img src="https://raw.githubusercontent.com/simonjacknine/next/f8ca33fbacf14aca8d17c324d366c4e4a03fdace/docs/images/next.png" width="88" height="88" alt=""><br>
  Next! for Questie
</h1>

<p align="center">
  <strong>Target a quest from the tracker.</strong><br>
  Click the compass beside a quest in Questie to select its target or focus the quest.
</p>

<p align="center">
  <a href="https://github.com/simonjacknine/next/issues/156"><img src="https://img.shields.io/badge/Next%21_2.0-alpha-2563eb?logo=github" height="20" alt="Next! 2.0 alpha"></a>
  <a href="#installation"><img src="https://img.shields.io/badge/WoW-4%20clients-965b13" height="20" alt="WoW Forever, Classic Era, TBC Anniversary, Mists Classic"></a>
  <a href="https://github.com/simonjacknine/next-connect"><img src="https://img.shields.io/badge/Connect_API-v1-17756a" height="20" alt="Connect API version 1"></a>
  <a href="https://github.com/simonjacknine/addongazette"><img src="https://simonjacknine.github.io/addongazette/addons/badge.svg" height="20" alt="Addon Gazette supported"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/simonjacknine/next-for-questie?color=64748b" height="20" alt="MIT license"></a>
</p>

<p align="center">
  <a href="#installation"><strong>Installation</strong></a> ·
  <a href="https://github.com/simonjacknine/next">Next!</a> ·
  <a href="https://github.com/simonjacknine/next/issues/156">2.0 roadmap</a> ·
  <a href="https://github.com/simonjacknine/next-for-questie/tree/codex/issue-156-e04-questie">Source code</a> ·
  <a href="https://github.com/simonjacknine/next-for-questie/issues">Report a problem</a>
</p>

> [!IMPORTANT]
> **Development alpha.** Use a separate WoW profile and matching test packages. If you play with [Next! 1.9.x](https://github.com/simonjacknine/next/releases/latest), keep your existing setup.

## Installation

**Preview clients** · WoW Forever, Classic Era, TBC Anniversary, Mists Classic. Install the matching host version for your client.

Use the **Next! 2.0.0-alpha.13** test set. Close WoW and back up your addon folders and SavedVariables first.

| Install | Purpose |
| --- | --- |
| [Next! Connect](https://github.com/simonjacknine/next-connect) | Manages the plugin and its settings. |
| [Next!](https://github.com/simonjacknine/next) | Provides the targeting button, keybinds and macros. |
| [Questie](https://github.com/Questie/Questie) with its tracker enabled | Supplies the Questie tracker. |
| **NextQuestie** | Connects Questie to Next!. |

Extract the plugin under `Interface/AddOns` so that `NextQuestie/NextQuestie.toc` exists. Enable all four addons and type `/nextconnect` in game.

## Using the compass

| Action | Result |
| --- | --- |
| Left-click | Select a target for this quest. |
| Right-click | Focus the quest or clear its focus. |
| Adjust **Button spacing** in Next! | Move the compasses closer to or farther from the tracker. |

The buttons follow the tracker as you scroll, drag or resize it. They hide in combat and refresh afterwards. Your previous button and spacing settings carry over.

**Missing buttons?** Make sure the full Questie addon and its tracker are enabled. QuestieDB supplies quest data separately. A compass appears when Next! has a target for a visible quest.

[Try the pilot checklist](https://github.com/simonjacknine/next/blob/f8ca33fbacf14aca8d17c324d366c4e4a03fdace/docs/architecture/e04.md) · [Add OpenXP guide targets](https://github.com/simonjacknine/next-for-openxp)

## Support

Run `/nextconnect status Questie` in the current Connect build.
In your public [issue](https://github.com/simonjacknine/next-for-questie/issues/new), share **only the affected status line**, the client build, relevant versions and steps to reproduce the problem.
On older versions, copy just that line from `/nextconnect status`. Hide chat, names and paths in screenshots. Keep full status lists, debug output, deletion codes and SavedVariables private.

[Feedback privacy and deletion](https://feedback.jacknine.org/privacy)

<details>
<summary><strong>Rollback and development</strong></summary>

Close WoW before switching versions. Remove the alpha folders and restore your original addon folders. Keep your SavedVariables backup until you have checked your settings in game.

- [Source and tests](https://github.com/simonjacknine/next-for-questie/tree/codex/issue-156-e04-questie) · [Changes](https://github.com/simonjacknine/next-for-questie/blob/codex/issue-156-e04-questie/docs/release-enUS.md)
- [Technical reference](https://github.com/simonjacknine/next-for-questie/blob/codex/issue-156-e04-questie/docs/host.md) · [Release checks](https://github.com/simonjacknine/next-for-questie/blob/codex/issue-156-e04-questie/docs/release.md)
- [License](LICENSE) · [Report a problem with the base addon](https://github.com/simonjacknine/next/issues)

Run `python -m pytest -q tests` from the development checkout with pytest and Lupa installed.

</details>
