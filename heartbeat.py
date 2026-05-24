from bot.commands import create_bot
from core.config import Config

config = Config.from_env()
bot = create_bot(config)

bot.run(config.discord_token)