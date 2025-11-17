$(document).ready(function(){
	if (window.location.pathname.match(/sign-up/)){
	  aviation.formView = new App.FormView();
	}
});

App.FormView = Backbone.View.extend({
  container: $('article.js-form'),

  initialize: function(options) {
    _.bindAll(this, 'formSubmit');

    this.options = options

    this.service_levels = aviation.service_levels;
    this.render();
    this.setupForm();
    this.setInitialPlan();
  },

  render: function () {
    var template = App.Templates.form;
    if ('service_levels' in this) {
      this.container.append(template({ 'service_levels': this.service_levels }));
    }
  },

  setupForm: function () {
    var self = this,
      validator = this.createValidation();

    $('.plan').on('click', this.selectPlan);

    $('#sign-up-form').submit(this.formSubmit);
  },

  setInitialPlan: function () {
    var $initialPlan = $('#plan-Private'),
      plan = $initialPlan.find('input').val();

    $initialPlan.addClass('selected');
    $('#awarnys_service_level').val(plan);
  },

  selectPlan: function (e) {
    var $selectedPlan = $(e.target).closest('.plan'),
      plan = $selectedPlan.find('input').val();

    $('.plan').removeClass('selected');
    $selectedPlan.addClass('selected');
    $('#awarnys_service_level').val(plan);
  },

  register: function(data) {
    $.post(aviation.registerUrl, data)
      .done( function(resp) { 
        //## this allows us to pass the JWT auth header to a web-based session login,
        //## a normal window.location.href would not
        $.ajax({
          type: 'POST',
          url: resp.login_url,
          beforeSend: function(xhr){
            xhr.setRequestHeader('Authorization', 'JWT ' + resp.auth_token);
            xhr.setRequestHeader('Content-Type', 'application/json');
          },
          success: function(){
            //## we proceed to the welcome page after this (to welcome user and provide google analytics conversion data)
            window.location.replace(resp.redirect_url);
          }
        });
      })
      .fail( function(xhrRequest, textStatus, errorThrown) {
        var data = JSON.parse(xhrRequest.responseText);
        // clear old messages first
        $('span.error').each(function(){
          this.remove();
          $('#plans-error').html('');
        });
        // process errors
        $.each(data, function(key,value) {
          // set error messages
          if(key == 'awarnys_service_level') {
            $('#plans-error').html('Please select a plan');
          } else if (key == 'non_field_errors') {
            $('#id_password1').before('<span class="error">'+value+'</span>');
            $('#id_password1').parents('p').addClass('error');
          } else {
            var obj = $('#id_'+key);
            obj.before('<span class="error">'+value+'</span>');
            obj.parents('p').addClass('error');
          }
        });
      });
  },

  createValidation: function(){
    var validator = $('#sign-up-form').validate({
      rules: {
        awarnys_service_level: {
          required: true
        },
        first_name: {
          required: true,
          maxlength: 30
        },
        last_name: {
          required: true,
          maxlength: 30
        },
        email: {
          required: true,
          maxlength: 75,
          email: true
        },
        password1: {
          required: true
        },
        password2: {
          required: true,
          equalTo: '[name=password1]'
        },
        company: {
          required: true,
          maxlength: 30
        },
        short_name: {
          required: true,
          maxlength: 30
        }
      },
      errorPlacement: function(error, element) {
        element.next('span.msg').html(error);
        element.parents('p').addClass('error');
      },
      unhighlight: function(element) {
        $(element).next('span.msg').html('');
        $(element).parents('p').removeClass('error');
      }
    });

    return validator;
  },

  formSubmit: function(e) {
    e.preventDefault();
    var $form = $("#sign-up-form"),
    validator = this.createValidation(),
    self = this;

    if (!validator.form()) {
      return false;
    }

    self.register($form.serialize());
  },

  // isFormValid: function() {
  //   var formValid = true;



  // },

  // validate: function() {
  //   console.log('validate ran')
  //   // make sure fields are not empty

  //   var fields = [
  //     '#id_first_name',
  //     '#id_last_name',
  //     '#id_email',
  //     '#id_password1',
  //     '#id_password2',
  //     '#id_company',
  //     '#id_short_name',
  //     '.plans'
  //   ]


  //   return this.isFormValid();
  // },

  // save: function() {
  //   console.log('save ran')
  //   axios.post(aviation.registerUrl, {
  //     method: 'POST',
  //     headers: { 'Content-Type': 'application/json' },
  //     responseType: 'json',
  //     data: data,
  //     xsrfCookieName: 'csrftoken',
  //     xsrfHeaderName: 'X-CSRFToken'
  //   })
  //     .then(function (response) {
  //       console.log(response);
  //     })
  //     .catch(function (error) {
  //       throw error;
  //     });
  // }
});

var signUp = {
  getExpiration: function(exp) {
    var parts,
    month = 0,
    year = 0;

    if (exp) {
      parts = exp.split('/');
      if (parts[0]) {
        month = Math.round(parts[0].trim());
      }
      if (parts[1]) {
        year = Math.round(parts[1].trim().slice(-2));
      }
    }
    return [month, year];
  }
};

Handlebars.registerHelper('showPrice', function (products) {
  for (var idx in products){
    var _prod = products[idx];
    if (_prod.term === 'Yearly'){
      if (_prod.price === '0.00'){
        return "Free!";
      }
      else{
        return _prod.price + " / year";
      }
    }
  }
});

Handlebars.registerHelper('showCompanies', function(multiple_companies_allowed){
  if (multiple_companies_allowed){
    return "Unlimited Companies";
  } else {
    return "";
  }
});

Handlebars.registerHelper('showInvoicing', function(has_invoicing){
  if (has_invoicing){
    return "Invoicing";
  } else {
    return "";
  }
});
