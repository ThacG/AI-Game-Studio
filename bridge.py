"""Manual GitHub handoff. Only owner-authored text reaches the game repository."""

import base64
import os
import aiohttp

REPO = "ThacG/You-Asked-For-This"


async def publish(n, brief, request):
    branch = f"studio/ticket-{n}"
    path = f"docs/tasks/{n}.md"
    data = base64.b64encode(
        f"# Contract {n}\n\n{brief}\n\nCheck solo, team, touch and reset behaviour.\n".encode()
    ).decode()
    pulls = await request("GET", f"/pulls?state=all&head=ThacG:{branch}&base=main")
    if pulls:
        return pulls[0]["html_url"]
    branch_data = await request("GET", "/git/ref/heads/" + branch, missing=True)
    if branch_data is None:
        ref = await request("GET", "/git/ref/heads/main")
        await request("POST", "/git/refs", {"ref": "refs/heads/" + branch, "sha": ref["object"]["sha"]})
    existing = await request("GET", f"/contents/{path}?ref={branch}", missing=True)
    if existing is None:
        await request(
            "PUT",
            "/contents/" + path,
            {"message": f"Add reviewed task #{n}", "content": data, "branch": branch},
        )
    elif "".join(existing.get("content", "").split()) != data:
        raise ValueError("A different brief already exists. Review the branch on GitHub.")
    pr = await request(
        "POST",
        "/pulls",
        {
            "title": f"Studio handoff #{n}",
            "head": branch,
            "base": "main",
            "draft": True,
            "body": "Task brief only. Implement and test before review.",
        },
    )
    return pr["html_url"]


async def github(operation):
    token = os.getenv("ATLAS_GAME_PAT", "").strip()
    if not token:
        raise ValueError(
            "Optional integration • Set ATLAS_GAME_PAT in Railway for the game repository only."
        )
    async with aiohttp.ClientSession(
        headers={"Authorization": "Bearer " + token, "Accept": "application/vnd.github+json"},
        timeout=aiohttp.ClientTimeout(total=15),
    ) as s:

        async def request(method, path, body=None, missing=False):
            async with s.request(
                method, "https://api.github.com/repos/" + REPO + path, json=body, allow_redirects=False
            ) as response:
                if missing and response.status == 404:
                    return None
                if response.status not in (200, 201):
                    raise ValueError(
                        f"GitHub HTTP {response.status}. Inspect the branch and repository permissions before retrying."
                    )
                return await response.json()

        try:
            return await operation(request)
        except (aiohttp.ClientError, TimeoutError, KeyError, TypeError):
            raise ValueError(
                "GitHub did not confirm completion. Inspect the branch before retrying."
            ) from None


async def handoff(n, brief):
    return await github(lambda request: publish(n, brief, request))
