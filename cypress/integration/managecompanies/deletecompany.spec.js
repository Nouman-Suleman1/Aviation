import  "../../support/commands";

context('DeleteCompany', () => {
	it('Manage Companies - Delete Company', () => {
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
		cy.login(Cypress.env("email"), Cypress.env("password"));

		cy.url().should('include', '/identity/client/');
    
    /// identity
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should('have.attr', 'href').and('include', `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      })
    
		cy.url().should('include', `/${Cypress.env("sub_account")}/dashboard/`);
    
    /// click manage link
    cy.get('#top-nav-right > a.manage')
      .should('have.attr', 'href').and('include', '/user/list')
      .then((href) => {
        cy.visit(href);
      })
    
    cy.url().should('include', `/${Cypress.env("sub_account")}/user/list/`);
    
    /// click 'Companies' from the left menu
    cy.get('#main > div.nav-panel > nav > ul > li.companies.icon > a')
      .should('have.attr', 'href').and('include', `/${Cypress.env("sub_account")}/company/list/`)
      .then((href) => {
        cy.visit(href);
      })
    
    //add company

    cy.wait(1000);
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
    
    cy.wait(1000);
    
    cy.get('#company-list-table')
      .contains(companyData.companyName)

    /// select a company
    cy.get('#company-list-table tbody tr').each(($row) => {
      cy.wrap($row)
      .find('td:nth-child(1) a')
      .then(($el) => {
        if ($el.text().trim() === companyData.companyName) {
          cy.get($el).should('be.visible').click();
          return false
        }
      });
    });
    cy.wait(1000);

    cy.contains(`Edit ${companyData.companyName}`)
      .should("exist");

      cy.get('#delete-company-intent')
        .click({force: true});

      cy.wait(300);

      cy.contains(`Are you sure that you want to delete ${companyData.companyName}?`)
        .should("exist");
      /// click the YES button
      cy.get('#delete-company-yes')
        .click({force: true});

      // verify account was deleted
      cy.get('#company-list-table')
        .contains(companyData.companyName).should('not.exist');
	});
});