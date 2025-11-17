# aviation/tests/utils.py
from django.urls import reverse
from django.contrib.auth.models import User
from aviation.tests.factories import CategoryFactory, ClientFactory
from aviation.apps.account.middleware import PathBasedClientMiddleware

def register_and_login_user(client):
    PathBasedClientMiddleware.installed = True
    url = reverse('register')
    response = client.get(url)
    assert response.status_code == 200
    assert 'registration/signup.html' in [t.name for t in response.templates]

    data = {
        'email': 'test@example.com',
        'first_name': 'Test',
        'last_name': 'User',
        'password1': 'password123',
        'password2': 'password123',
        'company': 'test co',
        'short_name': 'test-co',
        'awarnys_service_level': 'Private'
    }

    response = client.post(url, data)
    assert response.status_code == 302

    user = User.objects.get(email='test@example.com')
    assert user is not None
    assert user.first_name == 'Test'
    assert user.last_name == 'User'
    
    login_data = {
        'email': 'test@example.com',
        'password': 'password123'
    }

    response_login = client.post('/identity/login/', login_data)
    response_l = client.get(response_login.url)

    
    return user
