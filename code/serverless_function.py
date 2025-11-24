import json
import time
import base64
import requests


def send_message(msg, chat_id, reply_message_id, token):
    """Отправляем текстовое сообщение в телегарам""" 
    data = {
        'chat_id': chat_id,
        'text': msg,
        'reply_to_message_id': reply_message_id
    }

    resp = requests.post(
        f"https://api.telegram.org/bot{token}/sendMessage",
        data=data,
        verify=False,
        timeout=60)

    return resp.text


def base_to_binary(photoBase64):
    """переводим картинку из Base64 в бинарный формат"""
    return base64.b64decode(photoBase64)


def send_image(msg, chat_id, reply_message_id, token, photoBase64):
    """Функция отправляющая сообщение в телегам"""

    data = {
        'chat_id': chat_id,
        'caption': msg,
        'reply_to_message_id': reply_message_id
    }

    # transform photo
    photo = base_to_binary(photoBase64)

    resp = requests.post(
        f"https://api.telegram.org/bot{token}/sendPhoto",
        data=data,
        files={'photo': photo},
        verify=False,
        timeout=60)

    return resp.text


def handler(event, context):
    """
    Основной обработчик с логикой - генерит картинку если надо и отправляет пользователю
    """

    text = event["params"]["text"]
    token = event["params"]["token"]
    reply_message_id = event["params"]["reply_message_id"]
    chat_id = event["params"]["chat_id"]

    # если в тексте сгенерированном ИИ агентом есть вопрос, то это не описание картинки
    # этот текст надо просто отправить как ответ пользователю
    if '?' in text:
        send_message(text, chat_id, reply_message_id, token)
        return ""

    # если текст это не вопрос то генерим картинку по этому тексту
    r = requests.post(
        url="https://llm.api.cloud.yandex.net/foundationModels/v1/imageGenerationAsync",
        headers={
            "Content-Type": "application/json",
            "Authorization": "Bearer " + context.token["access_token"]
            },
        data=json.dumps({
            "modelUri": "art://b1g72mp8tvf4b8lsnol4/yandex-art/latest",
            "generationOptions": {
                "aspectRatio": {
                    "widthRatio": "16",
                    "heightRatio": "9"
                    }
                },
            "messages": [
                {
                    "text": event["params"]["text"]
                }
                ]
            }),
        timeout=60
    )

    op_id = r.json()["id"]
    image = None
    # ждем пока создасться картинка
    while image is None:
        resp = requests.get(
            url=f"https://operation.api.cloud.yandex.net/operations/{op_id}",
            headers={
                "Authorization": "Bearer " + context.token["access_token"]
            },
            timeout=60)
        if "response" in resp.json():
            image = resp.json()["response"]["image"]
        time.sleep(20)

    # отправляем картинку вместе с текстом в чат пользователю
    send_image(text, chat_id, reply_message_id, token, image)

    return ""
