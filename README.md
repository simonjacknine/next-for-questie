# NEXT! for Questie

**WoW Forever · Test build for NEXT! 2.0.0-alpha.2**

Choose quest targets directly in the Questie tracker. Left-click the compass beside a quest to target a matching NPC. Right-click to focus that quest. The buttons follow visible rows as you scroll, move or resize the tracker.

## Try the pilot

1. Back up your addon folders and SavedVariables. Use a separate test profile on WoW Forever (interface 16001).
2. Install matching builds of [NEXT! Connect](https://github.com/simonjacknine/next-connect) and [NEXT!](https://github.com/simonjacknine/next), plus [Questie](https://github.com/Questie/Questie) with its tracker enabled.
3. Extract the plugin ZIP so that `Interface/AddOns/NextQuestie/NextQuestie.toc` exists. Enable all four addons and log in.
4. Type `/nextconnect` to enable or disable **Questie**. Use `/nextconnect status` to check host availability.

Adjust **Button spacing** in the NEXT! tracker options. The buttons hide in combat and refresh afterwards. QuestieDB can help find quest targets. The full Questie addon supplies the tracker.

The alpha uses your previous Questie button and spacing options, including character-specific choices. To roll back, exit WoW, remove the pilot folders and replace the entire `QuestTargets` folder with the standalone 1.9.x package. Keep your saved settings.

## Development

Run `python -m pytest -q tests` with pytest and Lupa installed. See the [host contract](docs/host.md) and [release checks](docs/release.md). Live-client checks remain required before release.
