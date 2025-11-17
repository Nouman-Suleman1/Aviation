from django import template

import logging

logger = logging.getLogger(__name__)

register = template.Library()

images = [
    "ase",
    "art",
    "bmp",
    "blp",
    "cd5",
    "cit",
    "cpt",
    "cr2",
    "cut",
    "dds",
    "dib",
    "djvu",
    "egt",
    "exif",
    "gif",
    "gpl",
    "grf",
    "icns",
    "ico",
    "iff",
    "jng",
    "jpeg",
    "jpg",
    "jfif",
    "jp2",
    "jps",
    "lbm",
    "max",
    "miff",
    "mng",
    "msp",
    "nitf",
    "ota",
    "pbm",
    "pc1",
    "pc2",
    "pc3",
    "pcf",
    "pcx",
    "pdn",
    "pgm",
    "PI1",
    "PI2",
    "PI3",
    "pict",
    "pct",
    "pnm",
    "pns",
    "ppm",
    "psb",
    "psd",
    "pdd",
    "psp",
    "px",
    "pxm",
    "pxr",
    "qfx",
    "raw",
    "rle",
    "sct",
    "sgi",
    "rgb",
    "int",
    "bw",
    "tga",
    "tiff",
    "tif",
    "vtf",
    "xbm",
    "xcf",
    "xpm",
    "3dv",
    "amf",
    "ai",
    "awg",
    "cgm",
    "cdr",
    "cmx",
    "dxf",
    "e2d",
    "egt",
    "eps",
    "fs",
    "gbr",
    "odg",
    "svg",
    "stl",
    "vrml",
    "x3d",
    "sxd",
    "v2d",
    "vnd",
    "wmf",
    "emf",
    "art",
    "xar",
    "png",
    "webp",
    "jxr",
    "hdp",
    "wdp",
    "cur",
    "ecw",
    "iff",
    "lbm",
    "liff",
    "nrrd",
    "pam",
    "pcx",
    "pgf",
    "sgi",
    "rgb",
    "rgba",
    "bw",
    "int",
    "inta",
    "sid",
    "ras",
    "sun",
    "tga"
]


@register.simple_tag
def is_an_image(url, previewURL):
    if url is None:
        return ""

    logger.info('is_an_image {}'.format(url, previewURL))
    attachment = url.split('&env')[0].split('?')[1]
    attachment = attachment.replace('.600x600_q85.jpg', '')
    try:
        ext = attachment.split('.')[1]
    except IndexError:
        ext = ""
    if ext in images:
        return ""

    if previewURL is None or previewURL == "":
        return "onclick=window.open('{}','_blank')".format(url.replace(" ", "%20"))

    return "onclick=window.open('{}','_blank')".format(previewURL.replace(" ", "%20"))


@register.simple_tag
def preview_img(url):
    if url is None:
        return ""

    logger.info('preview_img {}'.format(url))
    attachment = url.split('&env')[0].split('?')[1]
    if attachment is None:
        return ""

    attachment = attachment.replace('.600x600_q85.jpg', '')
    return ""
    # ext = attachment.split('.')[1]
    # if ext in images:
    #     return "preview"
    #
    # return ""
