context('FilterCompaniesByActiveOrInactive', () => {
	it('Should filter companies', () => {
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

    //deselect active on company edit dialog
    cy.get('#id_active').click()

    cy.get('input[id="id_name"]').invoke('val').then((company_name) => {
      cy.get('#edit-company-submit').click()
      cy.wait(3000)

      // select inactive users in company filter dropdown
      cy.get('#company_filter_chosen').click({ delay: 300 })
      cy.get('.active-result').eq(1).click({ delay: 300 })

      //verify inactive users list contains that company name and click it
      cy.get('#company-list-table > tbody > tr').contains(company_name).click()

      //select active on edit companies dialog
      cy.get('#id_active').click()
      cy.get('#edit-company-submit').click()
      cy.wait(3000)

      // select active users in company filter dropdown
      cy.get('#company_filter_chosen').click({ delay: 300 })
      cy.get('.active-result').eq(0).click({ delay: 300 })

      //verify active users list contains that company name
      cy.get('#company-list-table > tbody > tr').contains(company_name)
    })
	});
});