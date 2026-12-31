#!/bin/zsh
set -eu
cd "${0:A:h}"
target="${LANTERN_TARGET:-./Deck Lantern.app}"
app="$target/Contents"
mkdir -p "$app/MacOS" "$app/Resources"
/usr/bin/python3 - <<'PY'
import json,re
from pathlib import Path
from catalog_path import cards as load_cards
cards=load_cards()
from heroes import build
Path("heroes.json").write_text(json.dumps(build(cards)))
ids={c['dbfId']:c['id'] for c in cards}
minions={c['id']:[ids.get(c.get('battlegroundsNormalDbfId'),c['id']),' '.join(re.sub('<[^>]*>|\[x\]','',c.get('text','')).split()),c.get('races',[])] for c in cards if c.get('type') in ('MINION','ENCHANTMENT','BATTLEGROUND_SPELL','HERO_POWER')}
Path('minions.json').write_text(json.dumps(minions))
catalog={x['id']:[x['dbfId'],x['name'],x.get('cost',-1),x.get('cardClass',''),x.get('type',''),x.get('spellSchool','')] for x in cards}
Path('catalog.json').write_text(json.dumps(catalog,separators=(',',':')))
PY
flags=()
if [[ -n "${LANTERN_RUNTIME:-}" ]]; then
    flags+=(-D STANDALONE -target arm64-apple-macos14.0)
    /usr/bin/python3 -c 'from artwork import portrait_ids; print(*portrait_ids(),sep="\n")' > "$app/Resources/portraits.txt"
elif [[ -d art ]]; then ditto art "$app/Resources/art"; fi
cp archive.py heroes.py heroes.json shop.py minions.json positioning.py tracker.py opening.py coach.py battlegrounds.py combat.py catalog.json "$app/Resources/"
cp Info.plist "$app/"
swiftc "${flags[@]}" -swift-version 5 -module-cache-path "${TMPDIR}/DeckLanternModules" main.swift Tribes.swift Emblems.swift Traits.swift Hover.swift PortraitPack.swift History.swift -o "$app/MacOS/DeckLantern"
icons=$(mktemp -d)/DeckLantern.iconset
mkdir "$icons"
"$app/MacOS/DeckLantern" --icons "$icons"
iconutil -c icns "$icons" -o "$app/Resources/DeckLantern.icns"
codesign --force --sign - "$target"
