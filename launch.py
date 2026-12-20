"""Run separate Discord bots in one Railway container, sharing only the project database."""

import asyncio
import os
import signal
import sys

SHARED = {
    "PATH",
    "PYTHONUNBUFFERED",
    "LANG",
    "TZ",
    "HOME",
    "GUILD_ID",
    "OWNER_ID",
    "DB_PATH",
    "SSL_CERT_FILE",
    "SSL_CERT_DIR",
}


def workers(env):
    common = {k: v for k, v in env.items() if k in SHARED}
    yuki = {k: v for k, v in env.items() if k.startswith(("YUKI_", "AI_"))}
    token = env["DISCORD_TOKEN"].strip()
    yield "bot.py", {**common, **yuki, "DISCORD_TOKEN": token}
    other = env.get("ATLAS_TOKEN", "").strip()
    if other and other == token:
        print(
            "Atlas disabled • ATLAS_TOKEN must belong to a different Discord application.", flush=True
        )
    elif other:
        atlas = {k: v for k, v in env.items() if k.startswith("ATLAS_")}
        yield "atlas.py", {**common, **atlas, "ATLAS_TOKEN": other}


async def supervise(path, env, stop):
    delay = 15
    while not stop.is_set():
        started = asyncio.get_running_loop().time()
        child = await asyncio.create_subprocess_exec(sys.executable, "-u", path, env=env)
        try:
            await child.wait()
        finally:
            if child.returncode is None:
                try:
                    child.terminate()
                except ProcessLookupError:
                    pass
                await child.wait()
        if stop.is_set():
            return
        if asyncio.get_running_loop().time() - started > 300:
            delay = 15
        print(
            f"{path} stopped. Retrying in {delay}s. Check bot token, server installation and intents.",
            flush=True,
        )
        await asyncio.sleep(delay)
        delay = min(300, delay * 2)


async def main():
    stop = asyncio.Event()
    for sig in (signal.SIGINT, signal.SIGTERM):
        asyncio.get_running_loop().add_signal_handler(sig, stop.set)
    async with asyncio.TaskGroup() as group:
        processes = [group.create_task(supervise(path, env, stop)) for path, env in workers(os.environ)]
        await stop.wait()
        for task in processes:
            task.cancel()


if __name__ == "__main__":
    asyncio.run(main())
