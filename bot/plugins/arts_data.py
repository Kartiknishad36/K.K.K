"""ASCII art catalog — 1000+ entries (quality set + generated pack)."""
from __future__ import annotations

QUALITY: dict[str, str] = {
    "teddy": "    ʕ•ᴥ•ʔ\n   /|    |\\n  (  teddy )",
    "dog": "  /^ ^\\n / 0 0 \\n V  V  V\n  |  |",
    "puppy": "   __\no-''|\\_____/)\n \\_/|_)     )\n    \\  __  /\n    (_/ (_/",
    "cat2": " /\\_/\\n( o.o )\n > ^ <",
    "roti": "  .------.\n /  roti  \\n'----------'",
    "pizza": "   /\\n  /🍕\\n /____\\",
    "coffee": "   ( (\n    ) )\n  .______.\n  |      |]\n  | coffee|\n  |______|",
    "car": "   ______\n  /|_||_\\`.__\n (   _    _ _\\n =`-(_)--(_)-'",
    "star": "    *\n   ***\n  *****\n   ***\n    *",
    "moon2": "    .\n   .  *\n  (  )  .\n   ''",
    "sun": "    \\ | /\n   - ( ) -\n    / | \\",
    "fish": "  ><(((('>",
    "bird": "   \\\n   (o>\n\\_//)\n \\_/_)\n  _|_",
    "rabbit": "  (\\_/)\n  ( •_•)\n  / >🥕",
    "fox": "  /\\_/\\n ( o.o )\n  > ^ <  fox",
    "bear": "  ʕ•́ᴥ•̀ʔ\n   bear",
    "lion": "   /\\_/\\n  ( o.o )\n   > ^ <  🦁",
    "tiger": "  /\\_/\\  tiger\n (='.'=)\n (\")_(\")",
    "cow": "   (__)\n   (oo)\n  /------\\n / |    ||\n*  ||----||\n   ^^    ^^",
    "pig": "  ^..^      /\n /_/ \\_____/\n    ||    ||",
    "duck": "  >\n (  >\n  ^^",
    "frog": "  @..@\n (----)\n( >__< )\n^^ ~~ ^^",
    "snake": "   __\n  /  \\___\n  \\      \\_\n   \\  ~~~~",
    "mouse": "  (\\__/)\n  (='.'=)o\n (\")_(\")",
    "elephant": "    __     __\n   /  \\~~~/  \\n .(     '     ').\n  >   elephant  <",
    "monkey": "   w  c( .. )o\n    \\__(--)/\n      ||  ||",
    "panda": "  ʕ •ᴥ• ʔ\n   panda",
    "koala": "  ʕ •ᴥ•ʔ\n  /|   |\\  koala",
    "owl": "  {o,o}\n  /)  )\n ---\"\"---",
    "bee": "   __\n  /  \\  bee\n  \\__/\n   ||",
    "butterfly2": "  \\ / \n  -o-\n  / \\",
    "rose2": "    @}}~~~\n   {  rose }",
    "flower": "   .-.\n  (   )\n   '-'\n    |\n   \\|/",
    "tree": "    /\\n   /  \\n  /____\\n    ||",
    "house": "    /\\n   /  \\n  /____\\n  | . .|\n  |__D_|",
    "heart2": "  ♥   ♥\n ♥  ♥  ♥\n  ♥   ♥\n    ♥",
    "fire": "   )\n  ) \\n (   )\n  \\ /",
    "water": "  ~~~~~\n ~  ~  ~\n  ~~~~~",
    "book": "  .--.\n /  .-|\n |  | |\n '--'",
    "phone": "  .----.\n  |[][]|\n  |[][]|\n  '----'",
    "laptop": "  .------.\n  | ____ |\n  |______|\n ////////",
    "clock": "   .-.\n  (o o)\n   '-'",
    "gift": "  .||.\n  \\||/\n  ||||",
    "cake": "   |||||\n  ======\n |  cake |\n  ======",
    "burger": "  ______\n /______\\n | burger|\n  ------",
    "icecream": "   ( )\n  (   )\n   \\ /\n    V",
    "donut": "   .---.\n  / o o \\n  \\ --- /\n   '---'",
    "apple": "   .\n  / \\n (   )\n  '-'",
    "banana": "   _\n  / )\n / /\n(_/",
    "mango": "   __\n  /  \\n | mango|\n  \\__/",
    "grapes": "   o o\n  o o o\n   o o",
    "car2": "   ____\n _/___ \\_\n|  _ _  |\n'-(_) (_)-'",
    "bike": "   __o\n =`\\<,\n  ( ) ( )",
    "plane": "     __|__\n--@--(_)--@--",
    "rocket": "    /\\n   /  \\n   |  |\n   |  |\n  /|/\\|\\n /_||||_\\",
    "robot": "  [o_o]\n  /| |\\n   d b",
    "alien": "  .-.\n (o o)\n  |=|\n  '-'",
    "ghost2": "  .-.\n (o o)\n |   |\n '^^^'",
    "skull": "  .-.\n (o.o)\n  |=|\n  '-'",
    "crown": " \\./\\./\n |****|\n '----'",
    "sword": "   /\\n   ||\n   ||\n  _||_",
    "shield": "  .--.\n /    \\n|      |\n \\    /\n  '--'",
    "music": "  \\n   \\  /\n    \\/|\n     ||",
    "drum": "  _____\n /     \\n|  ===  |\n \\_____/",
    "guitar": "  ||\n  ||\n  ||===\n  ||",
    "ball": "  .--.\n /    \\n \\    /\n  '--'",
    "football": "  .--.\n ( () )\n  '--'",
    "trophy": "  \\ /\n  | |\n  ===\n  | |",
    "medal": "   *\n  / \\n ( 1 )\n  '-'",
    "ok2": "  OK\n /||\\",
    "yes": "   ✓\n  YES",
    "no": "   ✗\n   NO",
    "lol": "  LOL\n \\o/",
    "hi2": "  HI\n /|\\",
    "bye2": "  BYE\n  \\o",
    "love2": " ♥ LOVE ♥",
    "kiss": "  :-*\n KISS",
    "smile": "  :-)\n SMILE",
    "sad": "  :-(\n  SAD",
    "angry": "  >:(\n ANGRY",
    "cool": "  B-)\n COOL",
    "wink": "  ;-)\n WINK",
    "sleep": "  -_- zzz\n SLEEP",
    "party": " \\o/ 🎉\n PARTY",
    "rain": "  ''''\n /||||\\n  rain",
    "snow": "  *  *  *\n * snow *\n  *  *  *",
    "cloud": "   ___\n _(   )_\n(_  __ _)",
    "rainbow": " .  .  .\n  \\ | /\n rainbow",
    "mountain": "    /\\n   /  \\n  /____\\",
    "wave": " ~~~~\n~  ~~  ~\n ~~~~",
    "eye": "  (•)\n  eye",
    "hand": "  ✋\n HAND",
    "peace": "  ✌\n PEACE",
    "thumbs": "  👍\n THUMBS",
    "poop": "  ~\n ( )\npoop",
    "money": "  $$\n MONEY",
    "diamond": "   /\\n  /  \\n  \\  /\n   \\/",
    "key": "  0==}\n  key",
    "lock": "  [ ]\n  lock",
    "bulb": "  ( )\n   H\n  bulb",
    "camera": "  [•]\n CAMERA",
    "tv": " .----.\n |____|\n  TV",
    "watch": "  (o)\n WATCH",
    "ring": "   O\n  ring",
    "shoe": "  __\n /__|\n shoe",
    "hat": "  ___\n /   \\n  hat",
    "glasses": " o-o\nglasses",
    "umbrella": "  .-.\n / | \\n   |",
    "chair": "  |-|\n  | |\n _|_|_",
    "table": " _____\n|     |\n |   |",
    "door": " +---+\n | o |\n |   |\n +---+",
    "window": " +-+-+\n | | |\n +-+-+",
    "bed": "  ____\n |____|\n  bed",
    "cup": "  | |\n  \\_/\n  cup",
    "plate": "  ___\n (   )\n plate",
    "spoon": "  O=\nspoon",
    "fork": " |||\n  |\n fork",
    "knife": "  __\n /  |\nknife",
    "bottle": "  .\n | |\n | |\nbottle",
    "egg": "  .-.\n (   )\n  '-'",
    "bread": " ______\n| bread|\n ------",
    "cheese": "  / \\n /___\\ncheese",
    "rice": "  ***\n *rice*\n  ***",
    "chai": "  ( )\n  chai",
    "samosa": "   /\\n  /__\\nsamosa",
    "dosa": "  ____\n /____\\n dosa",
    "idli": "  ( )\n  idli",
    "biryani": "  ***\nbiryani",
    "noodles": "  ~~~~\nnoodles",
    "pizza2": "  /🍕\\n pizza",
    "burger2": " [==]\nburger",
}

_EXTRA_NAMES = (
    "ant bat bison boar buffalo camel cheetah chicken crab crocodile deer dolphin "
    "donkey dragon eagle eel falcon flamingo giraffe goat goose hamster hawk hedgehog "
    "hippo horse hyena iguana jaguar jellyfish kangaroo kitten lamb leopard lizard "
    "lobster lynx magpie mole moose mosquito mule newt octopus orca ostrich otter ox "
    "parrot peacock pelican penguin pigeon pony poodle quail raccoon rat raven rhino "
    "rooster salmon scorpion seahorse seal shark sheep shrimp skunk sloth snail sparrow "
    "spider squid squirrel starfish stork swan termite toad turkey turtle vulture walrus "
    "wasp weasel whale wolf worm yak zebra puppy2 kitty bunny cub foal calf chick "
    "duckling piglet aloo bhaji chutney curry fry gobhi halwa kheer khichdi kofta korma "
    "mithai naan paneer paratha poha pulao raita rasgulla sabzi sev thali tikka toast "
    "upma uttapam waffle yogurt omelette pancake pasta pastry pie pretzel pudding roll "
    "sandwich sausage shawarma steak sushi taco wrap falafel hummus kebab momos "
    "springroll wonton anchor arrow axe balloon banner barrel basket battery bell "
    "blanket bolt bone book2 boot bowl bridge broom bucket button candle cannon chain "
    "chest coin compass couch cradle crate cross crystal cube curtain dagger dart desk "
    "dice disk doll dome drawer fan feather fence flag flask frame gem globe hammer "
    "harp helmet hook horn hourglass jar jewel kettle ladder lamp lantern leaf map "
    "mask mirror nail needle net note paddle paint paper pearl pipe piston plank plant "
    "pot prism puzzle quill raft rake reel ribbon rock rope ruler sack saddle scale "
    "screw scroll seed shell sign spark sphere spike spine spool spring staff stamp "
    "stone string tent tile torch tower toy track tray tube vase veil wagon wand web "
    "wheel whip whistle wire wrench yarn zip grin smirk blush cry laugh shock think "
    "yawn dizzy sick nerd devil angel clown zombie vampire witch wizard ninja pirate "
    "knight king2 queen prince princess hero villain check cross2 dot line plus minus "
    "star2 heart3 spade club diamond2 note2 hash at amp percent dollar euro rupee yen "
    "btc soap brush pen pencil bag box can salt sugar honey butter jam pickle papad "
    "popcorn chips cookie biscuit chocolate candy gum lollipop juice milk tea water2 "
    "dal lassi jalebi ladoo barfi pakora vada soup salad"
).split()


def _mini(name: str, icon: str = "✦") -> str:
    n = (name or "?")[:14]
    return f"  {icon}\n {n}\n  {icon}"


def _build() -> dict[str, str]:
    out = dict(QUALITY)
    icons = ["🐾", "🍽", "◆", "☺", "•", "★", "○", "▲"]
    for i, name in enumerate(_EXTRA_NAMES):
        key = name.lower().strip()
        if key and key not in out:
            out[key] = _mini(key, icons[i % len(icons)])
    n = 1
    while len(out) < 1000:
        key = f"art{n}"
        if key not in out:
            out[key] = _mini(key, "✦")
        n += 1
    return out


ARTS: dict[str, str] = _build()


def list_names() -> list[str]:
    return sorted(ARTS.keys())


def get_art(name: str) -> str | None:
    return ARTS.get((name or "").lower().strip())
