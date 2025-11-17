"Project-wide exceptions"


class Bail(Exception):

    def __init__(self, url, message=None, *args, **kwargs):
        super(Bail, self).__init__(*args, **kwargs)
        self.url, self.msg = url, message


class IncorrectParameterType(Exception):
    "The programmer passed a parameter of the wrong type"
    pass
