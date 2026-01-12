import re
from datetime import timedelta

from django.contrib.auth.hashers import check_password
from django.core.exceptions import ValidationError
from django.utils import timezone
from utils.generate_otp import generate_otp_code
from utils.send_notifications import send_sms


def validate_uz_number(value):
    if re.match(r'^\+998\d{9}$', value):
        return value
    else:
        raise ValidationError("Iltimos O'zbekiston telefon raqamini kiriting!")


def _validate_user_by_phone_numer(phone_number):
    from .models import User
    user = User.objects.filter(phone_number=phone_number, is_verified=True, is_active=True).first()
    if user:
        return {'result': "", 'error': f"{phone_number} already exists", "ok": False}
    else:
        return None


def _user_login(data):
    from .models import User
    password = data.get('password')
    phone_number = data.get('phone_number')
    user = User.objects.filter(phone_number=phone_number, is_verified=True, is_active=True).first()
    if not password or not phone_number:
        return {'result': '', 'error': 'No password or phone number provided.', 'ok': False}
    if not user:
        return {'result': '', 'error': 'User does not exist.', 'ok': False}
    if check_password(password, user.password) is False:
        return {'result': '', 'error': 'Incorrect password.', 'ok': False}
    return user


def _generate_otp(user_id: int, expires_at=1, reset=False):
    from .models import OTP
    if user_id is None:
        return {'error': 'user_id is required and cannot be None'}
    otp_code = generate_otp_code()
    otp = OTP.objects.create(user_id=user_id, otp_code=otp_code, reset=reset)
    otp.expires_at = otp.created_at + timedelta(minutes=expires_at)
    otp.save()
    return otp


def _send_otp(phone_number, otp_code: int, type: bool):
    if not type:
        message = "MBGstore.uz saytiga ro‘yxatdan o‘tish uchun tasdiqlash kodi: {}".format(otp_code)
    else:
        message = "MBGstore.uz saytida parolni tiklash uchun tasdiqlash kodi: {}".format(otp_code)
    return send_sms(message=message, phone_number=phone_number)


def _check_max_resend_limit(all_otp):
    latest_otp = all_otp.order_by('-created_at').first()
    if len(all_otp) >= 3 and latest_otp.created_at > timezone.now() - timedelta(hours=12):
        return (
            {'result': '',
             'error': f'Maximum resend limit exceeded for the last '
                      f'{latest_otp.created_at + timedelta(hours=12)} hours',
             'new_otp_time': f'{latest_otp.created_at + timedelta(hours=12)}', 'ok': False})
    return None


def _max_resend_limit_delete(all_otp, new_otp: str):
    latest_otp = all_otp.order_by('-created_at').exclude(otp_key=new_otp).first()
    if latest_otp and latest_otp.created_at < timezone.now() - timedelta(hours=12) and len(all_otp) >= 3:
        _sof_delete(all_otp.exclude(otp_key=new_otp))


def _get_user_otp_key(otp_key: str):
    from .models import OTP
    user = OTP.objects.filter(otp_key=otp_key).first()
    if user:
        # user = User.objects.filter(otp__otp_key=otp_key, otp__deleted_at=None, ).first()
        return user.user
    return {'result': "", 'error': "User does not exist", 'ok': False}


def _check_otp_not_exper(all_otp, key=None):
    if key is not None:
        if all_otp and all_otp.order_by('-created_at').first().otp_key != key:
            return {'result': '', 'error': 'A verification code has been sent and has not expired', 'ok': False},
    if len(all_otp) != 0:
        if all_otp.order_by('-created_at').first().expires_at > timezone.now():
            return {'result': '', 'error': 'A verification code has been sent and has not expired', 'ok': False},
    return None


def _validate_date_otp(data):
    otp_code = data.get('otp_code')
    otp_key = data.get('otp_key')
    if not otp_code or not otp_key:
        return {'result': '', 'error': 'otp_code and otp_key are required.', 'ok': False}
    if not isinstance(otp_code, str) or not isinstance(otp_key, str):
        return {'result': '', 'error': 'otp_code and otp_key are required.', 'ok': False}
    return {'otp_code': otp_code, 'otp_key': otp_key}


def _validate_otp_code(otp_code: str, otp_key: str, reset=False):
    from .models import OTP
    otp = OTP.objects.filter(otp_key=otp_key, reset=reset).first()
    if not otp:
        return {'result': '', 'error': 'otp_code request limit exceeded', 'ok': False}
    otp.request_count += 1
    otp.save(update_fields=['request_count'])
    if otp.otp_code != otp_code:
        return {'result': '', 'error': 'otp_code does not match.', 'ok': False}
    if otp.expires_at < timezone.now() - timedelta(minutes=1):
        return {'result': '', 'error': 'otp_code expired', 'ok': False}
    if otp.request_count > 2:
        return {'result': '', 'error': 'otp_code request limit exceeded', 'ok': False}
    return otp


def _validate_otp_key_resend(otp_key):
    user = _get_user_otp_key(otp_key)
    if isinstance(user, dict):
        return user
    all_otp = user.otp_set.all()
    check_error = _check_max_resend_limit(all_otp)
    if check_error:
        return check_error
    if all_otp.order_by('-created_at').first().otp_key != otp_key:
        return {'result': '', 'error': 'A new otp can be generated only once using otp_key', 'ok': False}
    if all_otp.order_by('-created_at').first().created_at > timezone.now() - timedelta(minutes=1):
        return {'result': '', 'error': 'Otp code has not expired', 'ok': False}
    old_otp = all_otp.filter(otp_key=otp_key).first()
    otp = _generate_otp(user_id=user.id, reset=old_otp.reset)
    _max_resend_limit_delete(all_otp, new_otp=otp.otp_key)
    if not isinstance(otp, dict):
        if not _send_otp(phone_number=user.phone_number, otp_code=otp.otp_code, type=otp.reset):
            otp.deleted()
            return {'result': '', 'error': 'Произошла ошибка при отправке OTP-кода.', 'ok': False}
        return otp.otp_key
    return otp


def _delete_otp_all(user_id: int):
    from .models import OTP
    all_otp = OTP.objects.filter(user_id=user_id)
    _sof_delete(all_otp)


def _sof_delete(objs: list):
    try:
        for obj in objs:
            obj.deleted()
    except Exception as e:
        print(str(e))
