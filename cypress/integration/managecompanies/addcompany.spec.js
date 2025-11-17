context('AddCompany', () => {
	it('Should add a company', () => {
    //generate random company name
    var chars_for_name = 'abcdefghijklmnopqrstuvwxyz';
    var random_company_name = '';
    for(var ii=0; ii<10; ii++){
      random_company_name += chars_for_name[Math.floor(Math.random() * chars_for_name.length)];
    }

    let companyData = {
      companyName: random_company_name,
      remittanceEmail: 'aaa@gmail.com',
      billingInfoName: 'Darin',
    }

    /// login
		cy.visit('/');

		cy.get('#id_email')
			.type('caren@brush.cc', { delay: 30 })
			.should('have.value', 'caren@brush.cc');

		cy.get('#id_password')
			.type('Awarnys', { delay: 30 });

		cy.get('#login-button')
			.click();

		cy.url().should('include', '/identity/client/');
    
    /// identity
    cy.get('#sign-in > div > ul > li:nth-child(2) > a')
      .should('have.attr', 'href').and('include', 'awarnys-aviation')
      .then((href) => {
        cy.visit(href);
      })
    
		cy.url().should('include', '/awarnys-aviation/dashboard/');
    
    /// click manage link
    cy.get('#top-nav-right > a.manage')
      .should('have.attr', 'href').and('include', '/user/list')
      .then((href) => {
        cy.visit(href);
      })
    
    cy.url().should('include', '/awarnys-aviation/user/list/');
    
    /// click 'Companies' from the left menu
    cy.get('#main > div.nav-panel > nav > ul > li.companies.icon > a')
      .should('have.attr', 'href').and('include', '/awarnys-aviation/company/list/')
      .then((href) => {
        cy.visit(href);
      })
    
    /// click ADD button
    cy.get('#company-add')
      .click({ delay: 30 })
    
    /// enter information and select options (company name, remittance)
    cy.get('#id_name').type(companyData.companyName, { delay: 50 })
    cy.get('#id_billinginfo-remittance_email').type(companyData.remittanceEmail, { delay: 50 })
    cy.get('#id_billinginfo-name').type(companyData.billingInfoName, { delay: 50 })
    
    /// click ADD COMPANY button
    cy.get('#new-company-form > div.footer > input')
			.click();

    cy.wait(3000);
    /// verify categories
    cy.url().should('include', '/awarnys-aviation/company/list/');

    cy.get('#company-list-table')
      .contains(companyData.companyName)
	});
});