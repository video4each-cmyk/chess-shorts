import json, os, subprocess, sys, urllib.request, urllib.error

SKIP = {"puzzle-0HoXP", "puzzle-0HEko", "puzzle-0CSpP", "puzzle-0FQkP"}  # zaten YouTube'da
KEY = os.environ.get("BUFFER_API_KEY") or sys.exit("BUFFER_API_KEY secret bulunamadi")
REPO = os.environ["GITHUB_REPOSITORY"]

def api(query, variables=None):
    req = urllib.request.Request("https://api.buffer.com",
        json.dumps({"query": query, "variables": variables or {}}).encode(),
        {"Content-Type": "application/json", "Authorization": "Bearer " + KEY, "User-Agent": "chess-shorts"})
    try:
        out = json.load(urllib.request.urlopen(req, timeout=120))
    except urllib.error.HTTPError as e:
        sys.exit(f"Buffer hatasi {e.code}: {e.read().decode()[:500]}")
    if out.get("errors"):
        sys.exit("Buffer hatasi: " + json.dumps(out["errors"])[:500])
    return out["data"]

def gh(*args):
    return subprocess.run(["gh", *args], check=True, capture_output=True, text=True).stdout

channel = None
for org in api("query { account { organizations { id } } }")["account"]["organizations"]:
    q = "query($i: ChannelsInput!) { channels(input: $i) { id service } }"
    for c in api(q, {"i": {"organizationId": org["id"]}})["channels"]:
        if c["service"] == "youtube":
            channel = c["id"]
if not channel:
    sys.exit("Buffer'da bagli YouTube kanali yok")

releases = json.loads(gh("api", f"repos/{REPO}/releases?per_page=100"))
for r in sorted(releases, key=lambda r: r["created_at"]):  # en eskiden baslar
    tag = r["tag_name"]
    if tag in SKIP or "sent-to-buffer" in (r.get("body") or "") or not r["assets"]:
        continue
    pid = tag.replace("puzzle-", "")
    post = {
        "channelId": channel,
        "text": "Find the winning move! Puzzle from the Lichess open database. #chess #chesspuzzle",
        "schedulingType": "automatic",
        "mode": "addToQueue",
        "assets": [{"video": {"url": r["assets"][0]["browser_download_url"]}}],
        "metadata": {"youtube": {"title": f"Mate in 2! Can you solve it? #Shorts [{pid}]",
                                 "categoryId": "27", "madeForKids": False, "privacy": "public"}},
    }
    m = ("mutation($i: CreatePostInput!) { createPost(input: $i) { __typename "
         "... on PostActionSuccess { post { id } } ... on MutationError { message } } }")
    res = api(m, {"i": post})["createPost"]
    if "post" not in res:
        print(f"Durdu ({tag}): {res.get('message')}. Kalanlar sonraki calismada denenecek.")
        break
    gh("release", "edit", tag, "--notes", f"Puzzle {pid} (Lichess, CC0) sent-to-buffer")
    print("Buffer kuyruguna eklendi:", tag)
