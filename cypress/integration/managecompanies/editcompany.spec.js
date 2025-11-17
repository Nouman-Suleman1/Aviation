context('EditCompany', () => {
	it('Should edit a company', () => {
    /// login
    let companyName;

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
    cy.get('#company-list-table > tbody > tr:visible').first()
			.click();

    cy.get('input[id="id_name"]').invoke('val').then((companyName) => {
      /// add the letter 'z' to the company name and update
      cy.get('#id_name').clear()
      cy.get('#id_name').type(companyName + 'z', { force: true })

      cy.get('#edit-company-submit')
			.click()
      cy.wait(3000);

      //check the companies table contains updated company name
      cy.get('#company-list-table')
      .contains(companyName)

      /// delete the letter 'z' to the company name and update
      cy.get('#company-list-table > tbody > tr:visible').first()
			.click();

      cy.get('#id_name').clear()
      cy.get('#id_name').type(companyName, { force: true })

      cy.get('#edit-company-submit')
			.click()
      cy.wait(3000);

      //check the companies table contains updated company name
      cy.get('#company-list-table')
      .contains(companyName)
    })

	});
});