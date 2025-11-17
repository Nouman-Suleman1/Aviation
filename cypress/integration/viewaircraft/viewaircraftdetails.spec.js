context('ViewListOfAircraft', () => {
	it('Should show the list of aircrafts', () => {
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
    
    /// click aircraft link
    cy.get('#primary-nav > div > a.aircraft')
      .should('have.attr', 'href').and('include', '/awarnys-aviation/track/aircraft/')
      .then((href) => {
        cy.visit(href);
      })
    
    cy.url().should('include', '/awarnys-aviation/track/aircraft/');
    
    /// click on the aircraft link in the Make column
    cy.get('#aircraft-table > tbody > tr:visible').first().click()
    
    // verify aircraft details page exist
    cy.get('#aircraft').contains('Aircraft Details')
	});
});