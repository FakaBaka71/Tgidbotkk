import asyncio
from telethon import TelegramClient
from telethon.sessions import StringSession


async def main():
    api_id = int(input("Enter API ID: '29942245'))
    api_hash = input("Enter API Hash: '5dc52cafe231f850cc1c77630c258cce').strip()

    async with TelegramClient(
        StringSession(),
        api_id,
        api_hash
    ) as client:

        print("\n━━━━━━━━━━━━━━━━━━")
        print("TOPVEX SESSION CREATED")
        print("━━━━━━━━━━━━━━━━━━\n")

        print("TELEGRAM_SESSION=")
        print(client.session.save())

        print("\nKeep this session secret!")


asyncio.run(main())
