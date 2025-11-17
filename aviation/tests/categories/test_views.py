import json
import pytest
from django.urls import reverse
from django.urls.exceptions import NoReverseMatch
from django.utils.http import urlencode
from django.contrib.auth.models import User
from aviation.apps.account.models import ProfileClaim, Client
from aviation.tests.factories import ClientProfileFactory, ClientFactory, CategoryFactory, UserFactory
from aviation.apps.identities import models as identity_models
import time
from django.test import RequestFactory
from aviation.apps.account.middleware import PathBasedClientMiddleware
from aviation.apps.account import utils
from django.conf import settings
from django import http
from aviation.apps.enterprise.models import Company
from aviation.tests.utils import register_and_login_user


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
def test_list_view(client):
    user = register_and_login_user(client)
    
    
    category = CategoryFactory.create_trip_category(slug='trip')
    category = CategoryFactory.create_trip_category(slug='aircraft')
    awarnys_client = ClientFactory(name='Awarnys', owner=user)

    factory = RequestFactory()

    #Test Case for List View
    request = factory.get('/{}/trip/'.format(awarnys_client.slug))
    url = utils.redirect_client_url(request, awarnys_client.slug, 'category-list')
    response5 = http.HttpResponseRedirect(url)
    assert response5.status_code == 302
    assert Client.objects.count() == 1

    assert response5.url == '/{}/category/'.format(awarnys_client.slug)

    #Test Case for Edit View
    category = CategoryFactory()
    url = reverse('category-edit', kwargs={'pk': category.pk})
    response9 = http.HttpResponseRedirect(url)
    assert response9.url == '/{}/category/{}/edit/'.format(awarnys_client.slug, category.pk)
    PathBasedClientMiddleware.installed = False


@pytest.mark.django_db
def test_add_view(client):
    #Test case for add view
    factory = RequestFactory()
    url = reverse('category-new')
    response5 = http.HttpResponseRedirect(url)

    assert response5.status_code == 302
    assert 'category/new' in response5.url