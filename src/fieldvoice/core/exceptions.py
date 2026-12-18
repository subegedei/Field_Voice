class FieldVoiceError(Exception):
    """Expected, user-visible failure."""


class QueueFullError(FieldVoiceError):
    pass


class PermanentProviderError(FieldVoiceError):
    pass


class TransientProviderError(FieldVoiceError):
    pass


class DeviceError(FieldVoiceError):
    pass
