
App.FormView = Backbone.View.extend({
  container: $('article.js-form'),

  initialize: function(options) {
    _.bindAll(this, 'formSubmit');

    this.service_levels = aviation.service_levels;
    this.render();
    this.setupForm();
    this.setInitialPlan();
  },

  setInitialPlan: function() {
    var $initialPlan = $('#plan-Private'),
        plan = $initialPlan.find('input').val();

    $initialPlan.addClass('selected');
    $('#awarnys_service_level').val(plan);
  },

  render: function() {
    var template = App.Templates.form;
    if('service_levels' in this){
      this.container.append(template({'service_levels': this.service_levels }));
    }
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
            window.location.href = resp.redirect_url;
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

  setupForm: function() {
    var self = this,
      validator = this.createValidation();

    $('.plan').on('click', this.selectPlan);

    $('#sign-up-form').submit(this.formSubmit);
  },

  selectPlan: function(e){
    var $selectedPlan = $(e.target).closest('.plan'),
        plan = $selectedPlan.find('input').val();

    $('.plan').removeClass('selected');
    $selectedPlan.addClass('selected');
    $('#awarnys_service_level').val(plan);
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
  }
});
