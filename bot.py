import os, discord, aiohttp, asyncio
from discord import app_commands
from typing import Literal
from logic import connect,submit,review,top

guild=discord.Object(id=int(os.environ["GUILD_ID"]))
owner=int(os.environ["OWNER_ID"])
db=connect(os.getenv("DB_PATH","relay.db"))

class Client(discord.Client):
    async def setup_hook(self):
        await tree.sync(guild=guild)
    async def on_ready(self):
        print("StudioRelay online",flush=True)

client=Client(intents=discord.Intents.none(),allowed_mentions=discord.AllowedMentions.none())
tree=app_commands.CommandTree(client)

async def reply(i,text):
    await i.response.send_message(text[:1900],ephemeral=True)

@tree.command(guild=guild,description="Send an idea or bug privately to the owner. No personal details.")
@app_commands.checks.cooldown(3,60)
async def submit_ticket(i:discord.Interaction,kind:Literal["idea","bug","enemy","location","modifier","objective"],description:app_commands.Range[str,1,250]):
    try:
        num,state,n=submit(db,kind,description,i.user.id)
    except ValueError:
        return await reply(i,"Please enter a short description.")
    await reply(i,f"Ticket #{num} • {state} • {n} distinct submitter(s).")

@tree.command(guild=guild,description="Owner only • Top five by distinct submitters")
async def queue(i:discord.Interaction,state:Literal["pending","accepted","declined"]="pending"):
    if i.user.id!=owner:
        return await reply(i,"Owner only.")
    rows=top(db,state)
    await reply(i,"\n".join(f"#{num} [{k}] ×{n}  "+discord.utils.escape_markdown(t)[:300] for num,k,t,n in rows) or "Queue empty.")

@tree.command(guild=guild,description="Owner only • Accept into backlog or decline")
async def decide(i:discord.Interaction,ticket:app_commands.Range[int,1,999999999],decision:Literal["accepted","declined"]):
    ok=review(db,ticket,decision,i.user.id,owner)
    await reply(i,f"#{ticket} {decision}." if ok else "Owner only, or ticket unavailable.")

@tree.command(guild=guild,description="Owner only • Send your own sanitised brief to configured AI")
@app_commands.checks.cooldown(2,60)
async def plan(i:discord.Interaction,brief:app_commands.Range[str,1,500]):
    if i.user.id!=owner:
        return await reply(i,"Owner only.")
    url,key,model=[os.getenv(k,"") for k in ("AI_URL","AI_KEY","AI_MODEL")]
    if not (url.startswith("https://") and key and model):
        return await reply(i,"AI disabled. Set AI_URL, AI_KEY and AI_MODEL to enable.")
    await i.response.defer(ephemeral=True)
    payload={"model":model,"messages":[{"role":"system","content":"Design a Roblox co-op elevator contract for 1-6 players. Give objective, twist, solo fallback, counterplay and 3 playtests. Under 150 words, no code."},{"role":"user","content":brief}],"max_tokens":500}
    try:
        async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=40)) as s:
            async with s.post(url,headers={"Authorization":"Bearer "+key},json=payload,allow_redirects=False) as r:
                r.raise_for_status()
                msg=(await r.json())["choices"][0]["message"]["content"]
                if not isinstance(msg,str) or not msg.strip():
                    raise ValueError
    except (aiohttp.ClientError,asyncio.TimeoutError,KeyError,IndexError,TypeError,ValueError):
        msg="AI unavailable. Check provider settings, model, quota and endpoint."
    await i.followup.send(msg[:1800],ephemeral=True)

@tree.error
async def error(i,exc):
    if not i.response.is_done():
        await reply(i,"Please wait a minute." if isinstance(exc,app_commands.CommandOnCooldown) else "Command failed. Check service configuration.")

client.run(os.environ["DISCORD_TOKEN"])
