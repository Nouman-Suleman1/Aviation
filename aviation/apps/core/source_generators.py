from aviation.apps.core.utils import get_file_path

try:
    from io import StringIO
except ImportError:
    from io import StringIO

try:
    from PIL import Image as PILImage
except ImportError:
    import Image as PILImage

# pylint: disable=F0401
try:
    from pgmagick import Image as PgmagickImage
    from pgmagick import Blob
    from pgmagick._pgmagick import get_blob_data
except ImportError:
    import warnings
    warnings.warn('PGMagick is not installed.')


def pgmagick_image(source, **options):
    """
    Try to open the source file using pgmagick, to convert it into a ``png``
    and pipe it into a PIL Image ignoring any errors.
    """
    source.open()
    blob = Blob()
    blob.update(source.read())
    pgmagick_image = PgmagickImage(blob)

    if not pgmagick_image.isValid():
        return

    path, ext = get_file_path(source)
    if ext.lower() == '.pdf':
        pgmagick_image.scale('150%')
        pgmagick_image.density('400')
    pgmagick_image.write(blob, 'png')
    return PILImage.open(StringIO(get_blob_data(blob)))
