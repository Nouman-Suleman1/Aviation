$$.registerModule({
  name: 'errors',
  type: 'app',

  initialize: function(){
    _.bindAll(this, 'issueError');
  },

  hash: {        
    //image errors
    'UnknownImageError':        'We couldn\'t upload your image, sorry. Please try again and check the size and dimension guidelines.',
    'FileUploadTooLarge':       'File size must not exceed <%= size %>.',

    //input validation
    'MissingParameter':         'The <%= param %> field is required.',
    'InvalidType':              'value is of type <%= is %> but <%= expected %> was expected',
    'InvalidLength':            'length must be between <%= min %> and <%= max %>',
    'InvalidEmail':             '<%= email %>  is not a valid email',

    //global errors
    'APIDown':                  'We couldn\'t connect to our API. Please check your connection and try again.',
    'UnknownFailure':           'We couldn\'t load your data. Please refresh the page and try again.',
    'UnknownError':             'We\'ve encountered an unknown error. Please refresh the page and try again.',
    'InvalidValue':             '<%= param %>: <%= message %>', //this mapping won't work, too many options (lower case, upper case, too high, too low, etc)
    'InvalidLength':            '<%= param %> must be between <%= min %> and <%= max %> characters.',

    //to be expanded
    'js':                       '<%= message %>'
  },

  //##_getErrorText
  //obtain error text from internal hash
  _getErrorText: function(error){
    var val = ('entity' in error) ? this.hash[error.type][error.entity] : this.hash[error.type];

    if (!('type' in error)){
      val = error.message;
    }
    
    return (typeof val != 'undefined') ? val : 'An unknown error occurred.';
  },

  //##_replaceErrorText
  //use this to parse the error string with the args passed in
  _replaceErrorText: function(error, formula){
    //parse the formula with the error object based on type
    //run through lodash in case there are vars
    var template = _.template(formula);
    return template(error);
  },

  //##issueError
  //display an error alert
  //todo: make this emit an error event to new relic/middleware when ready
  //args
  //either data.error or data.errors must be included
  //{
    //errors: [],
    //error: {}
  //}
  //error objects look like:
  //{
  //  type: 'stringToMatchHashAbove' || other
  //  message: '', if custom message, otherwise this is generally ignored
  //  param: (optional) parameter with error
  //}
  issueError: function(data){
    var message = '',
        errorFromHash;

    //multiple, from object
    if ('errors' in data){
      for (var i = 0; i < data.errors.length; i++){
        if (i > 0){
          message += '<br />';
        }
        message += this.getError(data.errors[i]); 
      }
    } else {
    //single, regular path
      errorFromHash = this.getError(data);
      message = (errorFromHash) ? errorFromHash : data.error.message;
    }

    console.log('error: ' + message);

    return noty({ text: message });
    
  },

  //todo add precompilation
  templates: {},

  //##getError
  //made for custom handlers in case they need something special and just want the text
  getError: function(error){
    var formula = this._getErrorText(error);
    return this._replaceErrorText(error, formula);
  }
});