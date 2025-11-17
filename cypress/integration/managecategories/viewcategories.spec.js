context('ViewListOfCategoriesByIncome/Expense', () => {
	it('Should show the list of categories by income or expense', () => {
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
    
    /// click manage link
    cy.get('#top-nav-right > a.manage')
      .should('have.attr', 'href').and('include', '/awarnys-aviation/user/list/')
      .then((href) => {
        cy.visit(href);
      })    
    
    /// click category
    cy.get('#main > div.nav-panel > nav > ul > li:nth-child(2)')
      .click()
    
    // verify income and expense headings exists
    cy.get('#categories-show').contains('Income')
    cy.get('#categories-show').contains('Expense')
	});
});