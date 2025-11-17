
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
