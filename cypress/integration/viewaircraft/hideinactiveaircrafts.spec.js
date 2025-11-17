context('HideListOfInactiveAircraft', () => {
	it('Should hide list of inactive aircraft', () => {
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
    
    /// click inactive aircraft expand arrow
    cy.get('#inactive-aircraft-collapse > a')
			.click();
    // verify inactive lists displayed
    cy.get('#inactive-aircraft-table > tbody > tr').should('be.exist')

    /// click inactive aircraft expand arrow to hide inactive aircraft lists
    cy.get('#inactive-aircraft-collapse > a')
			.click();
    // verify inactive lists collapsed
    cy.get('.collapsible-target-collapsed').should('be.exist')
	});
});