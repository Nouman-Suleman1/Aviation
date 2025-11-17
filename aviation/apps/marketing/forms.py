'''
Marketing forms
'''

from django import forms
from django.core import mail
from django.template.loader import render_to_string


class ContactForm(forms.Form):
    '''
    Contact form
    :: submits an e-mail
    '''
    name = forms.CharField(label='Name:')
    email = forms.EmailField(label='Email address:')
    message = forms.CharField(label='Question, comment, or issue:',
                              widget=forms.Textarea)

    def send_email(self):
        '''
        Send e-mail
        '''
        # send email using the self.cleaned_data dictionary
        subject = 'Awarnys Aviation - Contact form'

        message = render_to_string('marketing/messages/contact.txt', {
            'name': self.cleaned_data['name'],
            'email': self.cleaned_data['email'],
            'message': self.cleaned_data['message']
        })

        email = mail.EmailMessage(subject=subject,
                                  body=message,
                                  to=['support@awarnys.com'])
        email.send()
