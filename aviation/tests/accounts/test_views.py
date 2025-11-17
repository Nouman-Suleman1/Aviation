import json
import pytest
from django.urls import reverse
from django.urls.exceptions import NoReverseMatch
from django.utils.http import urlencode
from django.contrib.auth.models import User
from aviation.apps.account.models import ProfileClaim
from aviation.tests.factories import ClientProfileFactory, ClientFactory, CategoryFactory, UserFactory

@pytest.fixture
def user(db, django_user_model):
    user = django_user_model.objects.create_user(username='testuser', password='testpassword')
    assert User.objects.count() == 1
    return user

@pytest.fixture
def authenticated_client(client, user):
    client.force_login(user)
    return client

@pytest.mark.django_db
def test_register_view(client):
    url = reverse('register')

    # Test GET request
    response = client.get(url)
    assert response.status_code == 200
    assert 'registration/signup.html' in [t.name for t in response.templates]

    # Test valid POST request
    data = {
        'email': 'test@example.com',
        'first_name': 'Test',
        'last_name': 'User',
        'password1': 'password123',
        'password2': 'password123',
    }
    response = client.post(url, data)
    assert response.status_code == 302

    user = User.objects.get(email='test@example.com')
    assert user is not None
    assert user.first_name == 'Test'
    assert user.last_name == 'User'

@pytest.mark.django_db
def test_register_view_invalid_form(client):
    url = reverse('register')

    data = {
        'email': 'test@example.com',
        'first_name': 'Test',
        'last_name': 'User',
        'password1': 'password',
        'password2': 'differentpassword',
    }
    response = client.post(url, data)
    assert response.status_code == 200
    assert 'registration/signup.html' in [t.name for t in response.templates]
    form = response.context['form']
    assert not form.is_valid()
    assert 'password2' in form.errors

@pytest.mark.django_db
def test_register_view_with_claim(client):
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    client_model = ClientFactory(name='Test Client')
    claim = ProfileClaim.objects.create(
        hash='testhash',
        profile=ClientProfileFactory(
            email='claimed@example.com',
            first_name='Claimed',
            last_name='User',
            client=client_model,
        ),
    )
    print(claim)
    url = reverse('register') + '?' + urlencode({'claim': '3f990c8f54e6babf300b'})

    response = client.get(url)
    assert response.status_code == 200
    assert 'registration/signup.html' in [t.name for t in response.templates]
    form = response.context['form']
    assert form.initial['email'] == 'claimed@example.com'
    assert form.initial['first_name'] == 'Claimed'
    assert form.initial['last_name'] == 'User'

    # Test valid POST request with claim
    data = {
        'email': 'claimed@example.com',
        'first_name': 'Claimed',
        'last_name': 'User',
        'password1': 'password123',
        'password2': 'password123',
    }
    response = client.post(url, data)
    assert response.status_code == 302  # Should redirect to the claim URL

    user = User.objects.get(email='claimed@example.com')
    assert user is not None
    assert user.first_name == 'Claimed'
    assert user.last_name == 'User'

@pytest.mark.django_db
def test_register_view_ajax(client):
    url = reverse('register')
    data = {
        'email': 'ajax@example.com',
        'first_name': 'Ajax',
        'last_name': 'User',
        'password1': 'password123',
        'password2': 'password123',
    }

    # Test invalid AJAX POST request
    invalid_data = data.copy()
    invalid_data['password2'] = 'different password'
    response = client.post(url, invalid_data, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
    assert response.status_code == 200
    response_data = json.loads(response.content)
    assert not response_data['success']
    assert 'form_errors' in response_data['details']
    assert 'id_password2' in response_data['details']['form_errors']

    # Test valid AJAX POST request
    response = client.post(url, data, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
    assert response.status_code == 200
    response_data = json.loads(response.content)
    assert response_data['success']
    assert 'redirect' in response_data

    user = User.objects.get(email='ajax@example.com')
    assert user is not None
    assert user.first_name == 'Ajax'
    assert user.last_name == 'User'

@pytest.mark.django_db
def test_resend_invitation_no_pk():
    with pytest.raises(NoReverseMatch):
        reverse('resend-invitation', kwargs={'pk': None})

@pytest.mark.django_db
def test_resend_invitation_success(client, monkeypatch):
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    awarnys_client = ClientFactory(name='Awarnys')
    profile = ClientProfileFactory(client=awarnys_client, email='test@example.com')
    profile_claim = ProfileClaim.objects.create(profile=profile)

    url = reverse('resend-invitation', kwargs={'pk': profile.pk})

    monkeypatch.setattr('aviation.apps.utils.utils.is_ajax', lambda request: False)

    response = client.get(url)

    assert response.status_code == 302

@pytest.mark.django_db
def test_resend_invitation_ajax_success(authenticated_client, user, monkeypatch):
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    awarnys_client = ClientFactory(owner=user)
    profile = ClientProfileFactory(client=awarnys_client, email='testuser@gmail.com')
    profile_claim = ProfileClaim.objects.create(profile=profile)

    url = reverse('resend-invitation', kwargs={'pk': profile.pk})
    print(url)

    monkeypatch.setattr('aviation.apps.account.views._send_claim_email', lambda *args, **kwargs: None)
    monkeypatch.setattr('aviation.apps.utils.utils.is_ajax', lambda request: True)

    response = authenticated_client.get(url, HTTP_X_REQUESTED_WITH='XMLHttpRequest')
    print(response)

    assert response.status_code == 302

