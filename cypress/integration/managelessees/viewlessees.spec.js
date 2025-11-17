context('ViewListOfLessees', () => {
	it('Should show the list of lessees', () => {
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
    
    /// click 'Lessees' from the left menu
    cy.get('#main > div.nav-panel > nav > ul > li.lessees.icon > a')
      .should('have.attr', 'href').and('include', '/awarnys-aviation/lessee/')
      .then((href) => {
        cy.visit(href);
      })
    
    /// verify lessees exsit
    cy.url().should('include', '/awarnys-aviation/lessee/');

    cy.get('#lessee-list > div.table-wrapper > table > tbody > tr:visible').should('be.exist')
	});
});