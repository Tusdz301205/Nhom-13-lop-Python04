"""Price policy shared by JSON mapping and application workflows."""


def adult_fare(bands):
    flagged = [band for band in bands if band.get('is_adult') is True]
    if len(flagged) == 1:
        return flagged[0]['price']
    if len(flagged) > 1:
        raise ValueError('Chỉ được có một nhóm giá người lớn.')
    legacy = next((band for band in bands if band['min_age'] <= 18 <= band['max_age']), None)
    if legacy is None:
        raise ValueError('Chưa khai báo nhóm giá người lớn.')
    return legacy['price']
