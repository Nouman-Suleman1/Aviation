from rest_framework import (
    mixins,
    viewsets,
)

from django.http import JsonResponse

from django.db import connection
from django.conf import settings
from django.shortcuts import redirect

# from rest_framework.response import Response
# import json

from aviation.api.v2.apilogger import APILoggingMixin

class Table(APILoggingMixin,
               mixins.ListModelMixin,
               viewsets.GenericViewSet):

    def get_queryset(self, client_id):

        json_data = dict()

        if not self.validate_client_id(client_id) or not self.request.user.is_authenticated:
            return json_data

        cursor = connection.cursor()

        # ================================== ACCOUNTS_PAYABLE ================================== #

        cursor.execute("""
            SELECT financial_account.id, financial_account.title, client_company.id, client_company.name
            FROM financial_account
            INNER JOIN client_company ON financial_account.company_id = client_company.id
            WHERE financial_account.client_id = %s
            AND financial_account.account_type = 'P'
            AND financial_account.active = TRUE
            ORDER BY financial_account.company_id, financial_account.id ASC;""" % client_id)

        data = self.create_json(cursor, ["id", "title", "client_company_id", "client_company_name"])
        json_data["accounts_payable"] = data

        # ================================== AIRCRAFT ================================== #

        cursor.execute("""
            SELECT id, tail_number, model FROM track_trackedobject
            WHERE client_id = %s
              AND category_id = 3
              AND active = TRUE
            ORDER BY track_trackedobject.tail_number, track_trackedobject.model;""" % client_id)

        data = self.create_json(cursor, ["id", "tail_number", "model"])
        json_data["aircraft"] = data

        # ================================== OVERHEAD ================================== #

        cursor.execute("""
            SELECT id, title, description FROM track_trackedobject
            WHERE client_id = %s
              AND category_id = 16
              AND active = TRUE;""" % client_id)

        data = self.create_json(cursor, ["id", "title", "description"])
        json_data["overhead"] = data

        # ================================== PAYMENT_METHOD ================================== #

        cursor.execute("""
            SELECT financial_account.id, financial_account.title, financial_account.company_id, client_company.name
            FROM financial_account
            INNER JOIN client_company ON financial_account.company_id = client_company.id
            WHERE financial_account.client_id = %s
              AND(financial_account.account_type = 'B' OR financial_account.account_type = 'C')
              AND financial_account.active = TRUE
            ORDER BY financial_account.company_id, financial_account.id ASC;""" % client_id)

        data = self.create_json(cursor, ["id", "title", "client_company_id", "client_company_name"])
        json_data["payment_method"] = data

        # ================================== CATEGORIES ================================== #

        cursor.execute("""
            SELECT id, title, account_type FROM financial_account
            WHERE client_id = %s
              AND (account_type = 'E' OR account_type = 'I')
              AND active = TRUE;""" % client_id)

        data = self.create_json(cursor, ["id", "title", "account_type"])
        json_data["categories"] = data

        # ================================== PAYEE ================================== #

        cursor.execute("""
            SELECT id, name FROM expenses_payee WHERE client_id = %s
            ORDER BY name ASC;""" % client_id)

        data = self.create_json(cursor, ["id", "name"])
        json_data["payee"] = data

        # ================================== BILLING ================================== #

        cursor.execute("""
            SELECT id, name, is_company
            FROM invoices_billinginfo WHERE client_id = %s
            ORDER BY name ASC;""" % client_id)

        data = self.create_json(cursor, ["id", "name", "is_company"])
        json_data["billing"] = data

        return json_data

    def list(self, request, *args, **kwargs):

        client_id = self.get_client_id_from_request(self.request)
        data = self.get_queryset(client_id)
        return JsonResponse(data)

    def create_json(self, cursor, fields):
        objs = cursor.fetchall()
        json_data = []
        for obj in objs:
            data = dict()
            i = 0
            for thisField in fields:
                data[thisField] = obj[i]
                i = i + 1
            json_data.append(data)

        return json_data

    def get_client_id_from_request(self, request):
        """
        Return the current client id from the request.

        The id is not validated against the Client model, so there is no
        guarantee that the id corresponds to a client.

        If no id is found, ``None`` is returned.

        """
        if getattr(request, 'awarnys_client_id', None):
            return request.awarnys_client_id
        if hasattr(request, 'session') and 'awarnys_client_id' in request.session:
            return request.session.get('awarnys_client_id')

    def validate_client_id(self, client_id):
        if str(client_id).isdigit():
            return True
        else:
            return False
