import base64
import hashlib
import hmac
import os
import time
import urllib.parse

from loguru import logger


def post_to_robot(name, message: str):
    if os.environ.get("ENV") == "dev":
        logger.info("Development environment detected, skipping message post.")
        return
    # 这里可以实现将消息发送到某个机器人或通知系统的逻辑
    logger.info(f"Posting to robot: {message}")
    dingrobot_sec = "SEC85e87e3be4ad1ed9ed1a9679d8f365cb5aae24eefc5f2eb59333e906f48924fc"
    dingrobot_webhook = ("https://oapi.dingtalk.com/robot/send?"
                         "access_token=8f8417bb5991647971c689cf1a04213b97600c743f38a4124eb772726c1b85b3")
    timestamp = str(round(time.time() * 1000))
    secret = dingrobot_sec
    secret_enc = secret.encode('utf-8')
    string_to_sign = '{}\n{}'.format(timestamp, secret)
    string_to_sign_enc = string_to_sign.encode('utf-8')
    hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
    final_url = f"{dingrobot_webhook}&timestamp={timestamp}&sign={sign}"
    import requests
    headers = {'Content-Type': 'application/json;charset=utf-8'}
    data = {
        "msgtype": "markdown",
        "markdown": {
            "title": name,
            "text": message
        },
        "at": {
            "isAtAll": False
        }
    }
    response = requests.post(final_url, json=data, headers=headers)
    if response.status_code == 200:
        logger.info("Message posted successfully. {}", response.json())
    else:
        logger.error(f"Failed to post message. Status code: {response.status_code}, Response: {response.text}")
