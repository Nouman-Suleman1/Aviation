this["App"] = this["App"] || {};
this["App"]["Templates"] = this["App"]["Templates"] || {};

this["App"]["Templates"]["form"] = Handlebars.template(function (Handlebars,depth0,helpers,data) {
  this.compilerInfo = [4,'>= 1.0.0'];
  helpers = this.merge(helpers, Handlebars.helpers); data = data || {};
  var buffer = "", functionType="function", helperMissing=helpers.helperMissing, self=this;

  function program1(depth0,data) {
    
    var buffer = "", stack1, helper, options;
    if (helper = helpers.name) { stack1 = helper.call(depth0, {hash:{},data:data}); }
    else { helper = (depth0 && depth0.name); stack1 = typeof helper === functionType ? helper.call(depth0, {hash:{},data:data}) : helper; }
    if (helper = helpers.name) { stack1 = helper.call(depth0, {hash:{},data:data}); }
    else { helper = (depth0 && depth0.name); stack1 = typeof helper === functionType ? helper.call(depth0, {hash:{},data:data}) : helper; }
    if (helper = helpers.name) { stack1 = helper.call(depth0, {hash:{},data:data}); }
    else { helper = (depth0 && depth0.name); stack1 = typeof helper === functionType ? helper.call(depth0, {hash:{},data:data}) : helper; }

    stack1 = (helper = helpers.showCompanies || (depth0 && depth0.showCompanies),options={hash:{},data:data},helper ? helper.call(depth0, (depth0 && depth0.multiple_companies_allowed), options) : helperMissing.call(depth0, "showCompanies", (depth0 && depth0.multiple_companies_allowed), options));
    
    stack1 = (helper = helpers.showInvoicing || (depth0 && depth0.showInvoicing),options={hash:{},data:data},helper ? helper.call(depth0, (depth0 && depth0.has_invoicing), options) : helperMissing.call(depth0, "showInvoicing", (depth0 && depth0.has_invoicing), options)); 

    return buffer;
  }

  stack1 = helpers.each.call(depth0, (depth0 && depth0.service_levels), {hash:{},inverse:self.noop,fn:self.program(1, program1, data),data:data});

  return buffer;
});