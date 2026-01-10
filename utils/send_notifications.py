import requests
from django.conf import settings


def send_notification(message: str) -> None:
    try:
        print(requests.get(settings.TELEGRAM_API_URL + message))
    except Exception as e:
        print(f"Failed while sending request to telegram client: {e}")


def get_token():
    url = 'https://notify.eskiz.uz/api/auth/login'
    data = {
        'email': settings.EMAIL_ESKIZ,
        'password': settings.PASSWORD_ESKIZ
    }
    response = requests.post(url, data=data)
    if response.status_code != 200:
        print(response.json())
        return False
    return response.json()['data']['token']


def send(token: str, phone_number: str, message: str):
    url = 'https://notify.eskiz.uz/api/message/sms/send'
    data = {
        'mobile_phone': "{}".format(phone_number),
        'message': "{}".format(message),
        'from': "4546"
    }
    response = requests.post(url, data=data, headers={'Authorization': 'Bearer {}'.format(token)})
    if response.status_code != 200:
        print(response.json())
        return False
    return True


def send_sms(phone_number: str, message: str):
    token = get_token()
    if token is False:
        return False
    return send(token=token, phone_number=phone_number, message=message)
