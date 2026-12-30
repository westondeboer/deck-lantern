# Deck Lantern

A floating macOS companion for Hearthstone. Designed primarily for solo Battlegrounds, with a deck tracker and quest counters for constructed play.

Deck Lantern reads local game logs and suggests one action at a time. You make every play. It does not control the game, read process memory or send match data to a service.

## Build on macOS

Use a recent macOS version with Xcode Command Line Tools, SwiftUI, and the system Python 3. The reader expects Hearthstone under `/Applications/Hearthstone` and the English card catalog. There is no prebuilt app or signing certificate in this repository.

```sh
git clone https://github.com/westondeboer/deck-lantern.git
cd deck-lantern
/usr/bin/python3 artwork.py
./build.command
/usr/bin/python3 -m unittest -q
open "Deck Lantern.app"
```

The optional artwork step downloads portraits. Without it, portraits use initials. The first build downloads the public [card catalog](https://hearthstonejson.com/docs/cards.html) if missing. To refresh, replace the generated cards.json with a fresh English catalog, rerun the artwork step, quit the app and rebuild. The app is signed locally with an ad hoc signature.

### Enable game logs

Sign in to Hearthstone and open My Collection once so the local profile cache exists. If the game is not producing Power.log and Decks.log, quit it and merge these sections into `~/Library/Preferences/Blizzard/Hearthstone/log.config`. Preserve any other settings. Restart the game.

```ini
[Power]
LogLevel=1
FilePrinting=true
ConsolePrinting=false
ScreenPrinting=false
Verbose=true
[Decks]
LogLevel=1
FilePrinting=true
ConsolePrinting=false
ScreenPrinting=false
```

The latest session under `/Applications/Hearthstone/Logs` should update when you play. Logs may grow large. Use the spiral (Hearthstone) or crossed swords (Battlegrounds) in the macOS menu bar to restart the log reader if needed.

## Using the overlay

Drag the header to place the panel. Releasing it saves the top-left position across restarts and turns off window following. The panel moves inward if needed to fit the display. **Keep on top** is enabled by default. **Show outside Hearthstone** controls whether the panel stays visible when another app is active. The Deck Lantern menu controls visibility, click-through, compact mode, display, and optional window following. Hover over a portrait to see the enlarged card, its abilities and up to six effects. Moving away closes it, even with click-through enabled. The menu can restore a hidden panel.

### Battlegrounds

At hero selection, the panel automatically recommends a hero from the logged options using personal history and armor. Rerolls update the pick. No input is required in the overlay.

On macOS 14 or later, **Read lobby tribes automatically** in the menu enables local English text recognition. macOS may ask for Screen Recording permission. Declining keeps history and armor recommendations working. With access enabled, the reader samples only the frontmost Hearthstone game window during logged hero selection while the BG panel is open. Images stay in memory and are discarded after processing. It stops after two matching reads of five distinct tribes, when choices disappear, or after 90 seconds from match detection. The panel lists recognized tribes and keeps them across rerolls until the next match. Icons, hidden lists, unusual layouts or recognition errors can prevent a match or give an incorrect result.

The picker uses tribe mentions, common mechanics in the downloaded minion pool and selected hero synergies. It also uses your saved average placement, grouping skins with the base hero. Only completed Battlegrounds matches with a logged place from 1 to 8 count. The last observed leaderboard place can be inaccurate after a disconnect. Top-four counts are shown as successes out of games. Six neutral results at 4.5 are added only to the ranking calculation to reduce small-sample noise. Armor breaks ties. No external hero win rates are used. Hover to read a hero power and select the hero yourself in Hearthstone.

Oval minions show attack in gold on the left and health in red on the right. Minion portraits show logged abilities in fixed corners. A silver shield marks Taunt at top left, a gold sparkle marks Divine Shield at top right, a cyan arrow marks Reborn at bottom left and a skull marks Deathrattle at bottom right. Opponent badges reflect the last observed fight.

The top row shows the opponent’s last known board in this lobby, left to right. The bottom row shows a suggested order. Numbers under your portraits identify **current** slots. Mint rings highlight proposed changes. The scorer checks up to 5,040 arrangements using live stats, keywords, common triggers and earlier encounters. Opponents can change their board. Some effects are only available as base card text.

| Suggestion | How to read it |
|---|---|
| Buy or sell | Shop slots and board slots count from the left before rearrangement. A suggested purchase must be affordable before selling. |
| Buy spell or use power | The arrow points to a suggested target on your current board. Only supported effects produce advice. |
| Upgrade | Shows the next tier and gold remaining. Considers the round, board size, previous fight and available purchases. |
| Reroll | Looks for a free refresh, room to buy afterward, or a final roll for a freeze. |
| Freeze | Shows a card worth saving for next turn. Freezing keeps the whole Tavern. |

During combat only the round and approximate win chance remain. The estimate uses 200 seeded simulations with basic attacks, Taunt, shields, Windfury, poison and simplified Reborn. It omits summons, hero powers and many combat triggers. Even 100% can be wrong. A dash means the boards were unavailable.

### Constructed

Ranked estimates cards remaining and next-draw odds. Quests counts selected observed actions. Check the game for actual credit. Coach gives opening-hand guidance, turn suggestions and post-game reviews. Local rules cover some Pirate Rogue, Quest Mage and Shaman combinations. Missing events, discounts and generated cards can affect accuracy.

## Privacy and limits

The reader uses the offline cache filename to identify the local player. Up to 100 results and play histories are stored in `~/Library/Application Support/Deck Lantern/matches.json`. Keep personal logs, caches and match archives out of bug reports. The repository excludes generated catalogs, game data, artwork and app binaries. Setup requests public assets from [HearthstoneJSON](https://hearthstonejson.com/docs/images.html).

This is an independent project. Hearthstone and its artwork belong to Blizzard Entertainment. Check applicable game and tournament rules before using live assistance.
