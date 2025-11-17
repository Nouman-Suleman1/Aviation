from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

class HackyJSONWebTokenSerializer(TokenObtainPairSerializer):

    @property
    def username_field(self):
        return "username"
