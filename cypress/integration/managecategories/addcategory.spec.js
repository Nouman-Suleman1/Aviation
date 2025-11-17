context('AddCategory', () => {
	it('Should add a new category', () => {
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
    
    /// click 'Categories' from the left menu
    cy.get('#main > div.nav-panel > nav > ul > li:nth-child(2)')
      .click()
    
    /// click add button
    cy.get('.js-add').click()
    
    //
    
    /// enter information or select options (name, acccount type, parent category, options)

    var chars_for_title = 'abcdefghijklmnopqrstuvwxyz1234567890';
    var random_title = '';
    for(var ii=0; ii<15; ii++){
      random_title += chars_for_title[Math.floor(Math.random() * chars_for_title.length)];
    }

    cy.get('#id_title').type(random_title, { delay: 30 });
    
    
    /// click add button
    cy.get('#categories-form > div.footer > input')
			.click();
    
    /// verify the new category displays
    cy.wait(3000)
    
    cy.get('#categories-show').contains(random_title)
	});
});