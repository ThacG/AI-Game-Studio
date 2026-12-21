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
    "FOUNDER_ROLE_ID",
    "DB_PATH",
    "STUDIO_OPENAI_KEY",
    "STUDIO_CHAT",
    "STUDIO_AI_MODE",
    "STUDIO_LOG_ADVICE",
    "SSL_CERT_FILE",
    "SSL_CERT_DIR",
}


def workers(env):
    common = {k: v for k, v in env.items() if k in SHARED}
    yuki = {k: v for k, v in env.items() if k.startswith(("YUKI_", "AI_"))}
    yuki.update({k: env[k] for k in ("STUDIO_BRIDGE_SECRET", "PORT") if k in env})
    token = env["YUKI_TOKEN"].strip()
    yield "bot.py", {**common, **yuki, "YUKI_TOKEN": token}
    seen = {token}
    for role in ("atlas", "nova", "mira", "echo", "sage", "isla"):
        prefix = role.upper() + "_"
        other = env.get(prefix + "TOKEN", "").strip()
        if not other:
            continue
        if other in seen:
            print(
                f"{role.title()} disabled • duplicate token. Use a separate Discord application.",
                flush=True,
            )
            continue
        seen.add(other)
        settings = {k: v for k, v in env.items() if k.startswith(prefix)}
        path = role + ".py" if role in ("atlas", "isla") else "crew.py"
        yield path, {**common, **settings, prefix + "TOKEN": other, "STUDIO_ROLE": role}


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
            f"{env.get('STUDIO_ROLE', 'yuki')} stopped. Retrying in {delay}s. Check bot token, server installation and intents.",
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
