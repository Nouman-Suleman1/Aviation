context('InactivateCompanyAccount', () => {
	it('Should inactivate copany account', () => {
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
    
    /// select a company
    cy.get('#company-list-table > tbody > tr:visible').first().click()
    
      /// de-select the active checkbox
    cy.get('input[id="id_name"]').invoke('val').then((company_name) => {
      cy.get('#id_active')
        .uncheck()
    
      // click update button
      cy.get('#edit-company-submit')
        .click();
      cy.wait(3000)

      // select active users in company filter dropdown
      cy.get('#company_filter_chosen').click({ delay: 300 })
      cy.get('.active-result').eq(1).click({ delay: 300 })

      /// select the company again
      cy.get('#company-list-table > tbody > tr:visible').contains(company_name).click()

      cy.wait(3000)
      //verify active checkbox is de-selected
      cy.get('#id_active').should('not.be.checked')
    })
	});
});