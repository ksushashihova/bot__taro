import logging



bot_logger = logging.getLogger("bot")
bot_logger.setLevel(logging.INFO)
bot_logger_file_handler = logging.FileHandler("logs/bot.log", encoding='utf-8')
bot_logger_file_handler.setFormatter(
    logging.Formatter("%(asctime)s - %(levelname)s - %(message)s")
)
bot_logger.addHandler(bot_logger_file_handler)