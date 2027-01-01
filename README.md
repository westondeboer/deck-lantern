<p align="center">
  <img src="docs/screenshots/logo.png" width="88" alt="">
</p>
<h1 align="center">Deck Lantern</h1>
<p align="center">
  A free Hearthstone deck tracker for Mac with a floating Battlegrounds overlay.<br>
  Track remaining cards and draw odds in Ranked. Compare boards and plan your next Tavern buy.<br>
  <strong>Runs locally · No subscription · No tracker account</strong>
</p>
<p align="center">
  <a href="https://github.com/westondeboer/deck-lantern/releases/tag/v0.25.0"><strong>Download for Mac (preview)</strong></a> ·
  <a href="https://www.westondeboer.com/portfolio/deck-lantern/">Project page</a> ·
  <a href="#install-on-macos">Install</a> ·
  <a href="#screenshots">Screenshots</a> ·
  <a href="#controls">Controls</a> ·
  <a href="#privacy-and-limits">Privacy</a>
</p>

<p align="center">
  <img src="docs/screenshots/recruit.png" width="414" alt="Recruit panel with a Tavern purchase, the opponent’s last board and a suggested seven-minion lineup">
  &nbsp;
  <img src="docs/screenshots/card.png" width="284" alt="Hover preview of Timewarped Cub with its stats, Reborn, Deathrattle and a buff">
</p>

**Read the board from left to right.** In this example, the coach suggests leading with the Cub currently in slot **#2**. Mint rings mark minions to move. Hover over a portrait to see its abilities and buffs, even with click-through enabled.

## What’s free?

Every feature, including combat odds each round, shop advice, hero picks, Ranked draw odds and your full tracked match history. There’s no trial period, paid tier or per-game fee.

Deck Lantern reads Hearthstone’s local logs and calculates advice on your Mac. For example, your past finishes with a hero or tribe can influence the next hero suggestion without uploading a single game. You make every move in Hearthstone. You don’t need HSTracker or a cloud service.

**Optional extras** are free too. Lobby recognition reads tribe names on your Mac without saving or uploading frames. Portrait downloads fetch a fixed catalog from HearthstoneJSON independent of your matches. The host sees your IP address and image requests. [See what the app stores and how to clear it](SECURITY.md#data-boundaries).

## Screenshots

<table>
  <tr>
    <th width="50%">Battlegrounds hero selection</th>
    <th width="50%">Ranked opening hand</th>
  </tr>
  <tr>
    <td align="center" valign="top"><img src="docs/screenshots/heroes.png" width="292" alt="Millificent Manastorm recommended for a Mech lobby"></td>
    <td align="center" valign="top"><img src="docs/screenshots/opening.png" width="292" alt="Pirate Rogue coach recommends keeping one Toy Boat and replacing the duplicate"></td>
  </tr>
  <tr>
    <td>Compare your average placement and top-four finishes. The pick updates on rerolls and when lobby tribes are detected.</td>
    <td>See which cards to keep and why. Coach also suggests plays during your turn and reviews the match afterward.</td>
  </tr>
</table>

<p align="center">
  <img src="docs/screenshots/combat.png" width="292" alt="Compact combat bar showing round nine and an estimated 72 percent win chance">
</p>

During combat, the panel shrinks to the round and estimated win chance. The full board returns for recruiting. All screenshots use sample data.

## Install on macOS

### Download the Apple silicon preview

[Download Deck Lantern 0.25 ZIP](https://github.com/westondeboer/deck-lantern/releases/download/v0.25.0/Deck-Lantern-macOS-arm64.zip) · [Release notes and SHA-256](https://github.com/westondeboer/deck-lantern/releases/tag/v0.25.0)

Targets Apple silicon Macs running macOS 14 or newer. The app includes its own Python runtime. No Xcode or separate Python installation is needed.

> [!WARNING]
> This preview is ad hoc signed. It has no verified Developer ID or Apple notarization. Gatekeeper can block it. See [Apple’s safety guidance](https://support.apple.com/en-us/102445) before deciding whether to run it. Leave Gatekeeper enabled.

1. Download the ZIP and verify it against the release checksum. A matching hash checks the bytes only. It cannot establish publisher identity.
2. Extract the archive and move **Deck Lantern.app** to Applications. Launch it from there. Look for the spiral or crossed swords in the menu bar.
3. Enable Hearthstone logging as described below. The app initially uses initials. Choose **Download portraits from HearthstoneJSON** for artwork. This requests a fixed list of public images over HTTPS and caches them locally. Individual images may be missing.
4. Optionally enable **Read lobby tribes automatically**. A fresh install can run without Screen Recording permission.

### Build from source

Build from source on a Mac with Xcode Command Line Tools, SwiftUI and the system Python 3. Deck Lantern expects Hearthstone in `/Applications/Hearthstone` and uses the English card catalog.

```sh
git clone https://github.com/westondeboer/deck-lantern.git
cd deck-lantern
/usr/bin/python3 artwork.py
./build.command
/usr/bin/python3 -m unittest -q
open "Deck Lantern.app"
```

The first build downloads the public card catalog. The optional `artwork.py` step downloads portraits. Skip it to use initials instead. The build signs the app locally. To update, quit Deck Lantern, run `git pull --ff-only` and rebuild. To refresh the catalog, remove the generated `cards.json` in the project directory and rerun the artwork and build steps.

To package the preview from a clean checkout on Apple silicon, use `./package.command` with uv, Xcode Command Line Tools and Homebrew openssl@3 installed. It uses the CPython 3.14.11 standalone build from 20261215 and prints the ZIP path. The ZIP includes the reduced runtime and license notices. [Security notes](SECURITY.md) describe the trust boundaries.

### Enable game logs

Sign in to Hearthstone and open **My Collection** once to create the local profile cache. If the latest session in `/Applications/Hearthstone/Logs` already has updating `Power.log` and `Decks.log` files, you're ready to play.

<details>
<summary>Missing logs? Configure Hearthstone logging</summary>

Quit Hearthstone and merge the following sections into `~/Library/Preferences/Blizzard/Hearthstone/log.config`. Preserve your other settings, then restart Hearthstone.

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

Logs can grow large. If the reader stops, use **Restart log reader** in the Deck Lantern menu.

</details>

## Controls

Open the spiral or crossed swords in the macOS menu bar to switch views or restore a hidden panel.

| Action | How it works |
| --- | --- |
| Move | Drag the header. The panel remembers the position across restarts. |
| Always on top | On by default. Turn it off to hide the overlay when you switch away from Hearthstone. |
| Click through to game | Pass clicks to the game underneath. Turn it off to drag the panel or use its buttons. |
| Collapse or expand | Use **−** or **+** in the header. Combat collapses automatically. |
| Inspect a card | Hover to see the enlarged card and up to six effects. Move away to dismiss it. |

## Hero and tribe stats

Choose **Hero & tribe stats…** from the menu bar. Switch between the last **30 days**, **90 days** and **Lifetime**. Periods include today in local time. Sort heroes or tribes by games, average placement or top-four rate. Each row shows the top-four count and rate, plus first-place finishes. These are actual finishes without weighting.

**Tribes** uses your last observed combat-start board. A tribe needs at least three minions and more than half the board. Dual-type minions count for each listed tribe. All-type and untyped minions count only toward board size. Boards without a single majority are Mixed. Matches with no observed board stay out of tribe stats. Deck Lantern scans remaining local logs in the background to fill gaps in older records without changing their original snapshots.

A check marks tribes with at least three lifetime results. When the reader recognizes the lobby, the draft compares your average placement for each eligible matching tribe with your overall Battlegrounds average. It uses the same recency weights as hero history and dampens small samples. The strongest matching adjustment can raise or lower a hero score by up to eight points. Mixed boards never contribute a tribe adjustment. If recognition is off or the lobby is unreadable, the picker uses hero history and armor alone.

Deck Lantern saves completed Ranked and solo Battlegrounds records in SQLite without a match-count cap. The Coach view still shows the ten most recent Ranked reviews. On startup, existing `matches.json` records are imported by match ID without replacing stored snapshots. The old file remains intact. Previously discarded games cannot be recovered from that file.

To back up the complete archive, quit Deck Lantern and copy `~/Library/Application Support/Deck Lantern/` to a private location. Disk usage grows with your history.

## How the advice works

### Battlegrounds

**Hero picks** use the offered heroes, armor, your local results and any recognized lobby tribes. Armor breaks ties. You choose the hero in Hearthstone.

<details>
<summary>Personal history and tribe recognition</summary>

On macOS 14 or later, **Read lobby tribes automatically** in the menu enables local English text recognition. macOS may ask for Screen Recording permission. Declining keeps history and armor recommendations working. With access enabled, the reader samples only the frontmost Hearthstone game window during logged hero selection while the BG panel is open. Images stay in memory and are discarded after processing. It stops after two matching reads of five distinct tribes, when choices disappear, or after 90 seconds from match detection. The panel lists recognized tribes and keeps them across rerolls until the next match. Icons, hidden lists, unusual layouts or recognition errors can prevent a match or give an incorrect result.

The picker uses tribe mentions, common mechanics in the downloaded minion pool and selected hero synergies. It also uses your saved average placement, grouping skins with the base hero. Only completed Battlegrounds matches with a logged place from 1 to 8 count. The last observed leaderboard place can be inaccurate after a disconnect. The draft shows lifetime average, top-four rate and games played. For recommendations, games in the last 30 days have full weight, days 31–90 have half weight and older or undated games have quarter weight. Six neutral results at 4.5 reduce small-sample noise in the recommendation only. Armor breaks ties. No external hero win rates are used. Hover to read a hero power and select the hero yourself in Hearthstone.

</details>

**Board order.** Oval minions show attack in gold on the left and health in red on the right. Minion portraits show logged abilities in fixed corners. A silver shield marks Taunt at top left, a gold sparkle marks Divine Shield at top right, a cyan arrow marks Reborn at bottom left and a skull marks Deathrattle at bottom right. Opponent badges reflect the last observed fight.

The top row shows the opponent’s last known board in this lobby, left to right. The bottom row shows a suggested order. Numbers under your portraits identify **current** slots. Mint rings highlight proposed changes. The scorer checks up to 5,040 arrangements using live stats, keywords, common triggers and earlier encounters. Opponents can change their board. Some effects are only available as base card text.

| Suggestion | How to read it |
|---|---|
| Buy or sell | Shop slots and board slots count from the left before rearrangement. A suggested purchase must be affordable before selling. |
| Buy spell or use power | The arrow points to a suggested target on your current board. Only supported effects produce advice. |
| Upgrade | Shows the next tier and gold remaining. Considers the round, board size, previous fight and available purchases. |
| Reroll | Looks for a free refresh, room to buy afterward, or a final roll for a freeze. |
| Freeze | Shows a card worth saving for next turn. Freezing keeps the whole Tavern. |

During combat only the round and approximate win chance remain. The estimate uses 200 seeded simulations with basic attacks, Taunt, shields, Windfury, poison and simplified Reborn. It omits summons, hero powers and many combat triggers. Even 100% can be wrong. A dash means the boards were unavailable.

### Hearthstone deck tracking in Ranked

Ranked estimates cards remaining and next-draw odds. Quests counts selected observed actions. Check the game for actual credit. Coach gives opening-hand guidance, turn suggestions and post-game reviews. Local rules cover some Pirate Rogue, Quest Mage and Shaman combinations. Missing events, discounts and generated cards can affect accuracy.

## Privacy and limits

Deck Lantern does not control the game, read process memory or upload match data. The reader uses the offline cache filename to identify the local player. Match history stays in `~/Library/Application Support/Deck Lantern/matches.sqlite3` until you remove it. Keep personal logs, caches and match archives out of bug reports. The repository includes sample screenshots and excludes personal histories, raw logs, downloaded art files, generated catalogs and binaries. Setup requests public assets from [HearthstoneJSON](https://hearthstonejson.com/docs/images.html).

This is an independent project. Hearthstone and its artwork belong to Blizzard Entertainment. Check applicable game and tournament rules before using live assistance.
