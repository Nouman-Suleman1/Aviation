from django.db import models


class OAuthClient(models.Model):
    """
    A registered Awarnys API client.
    """
    name = models.CharField(max_length=255)
    client_id = models.CharField(max_length=255)
    client_secret = models.CharField(max_length=255)
    redirect_uri = models.CharField(
        max_length=255,
        help_text="URI to return user to your application.")
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'OAuth Client'
        verbose_name_plural = 'OAuth Clients'
        db_table = "api_oauth_client"

    def __unicode__(self):
        return '%s' % (self.name)

    def __str__(self):
        return '%s' % (self.name)

    def is_authenticated(self):
        """
        Always return True, used by DRF IsAuthenticated class.
        """
        return True
