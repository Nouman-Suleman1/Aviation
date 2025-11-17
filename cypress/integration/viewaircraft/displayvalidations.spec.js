context('DisplayValidationsOnMissingRequiredFields', () => {
	it('Should show validations on missing required fields', () => {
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
    
    /// click specific one
    cy.get('#aircraft-index > header > nav > a')
      .should('have.attr', 'href').and('include', '/awarnys-aviation/track/aircraft/new/')
      .then((href) => {
        cy.visit(href);
      })
    
    /// enter required information  tail number, make, model, serial number, owner, lease rate    
    cy.get('#id_tail_number').type('1', { delay: 30 });
    cy.get('#id_make').type('aa', { delay: 30 });
    cy.get('#id_model').type('aa', { delay: 30 });
    cy.get('#id_serial_number').type('3456', { delay: 30 });
    
    /// click Save button
    cy.get("header > nav.actions > button").click()
    
    //verify received validation message
    cy.get('#id_rate').should('have.length', 1)
    
	 });
});