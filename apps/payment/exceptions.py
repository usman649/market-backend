from rest_framework.exceptions import ValidationError


class BadRequestException(ValidationError):
    def __init__(self, click_trans_id, merchant_trans_id, error, merchant_prepare_id, detail=None, ok=False):
        self.detail = {
            'click_trans_id': click_trans_id,
            'merchant_trans_id': merchant_trans_id,
            'error': error,
            'merchant_prepare_id': merchant_prepare_id,
            'error_note': detail,
            'ok': ok,
            'result': ''
        }
