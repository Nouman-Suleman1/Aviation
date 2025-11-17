context('EditLessee', () => {
	it('Should edit a lessee', () => {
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
    
    /// select a lessee
    cy.get('#lessee-list > div.table-wrapper > table > tbody> tr:visible').first().click()
    
    /// modify name, billing email & address
    var chars_for_new_lessee = 'abcdefghijklmnopqrstuvwxyz1234567890';
    var random_lessee_name = '';
    for(var ii=0; ii<15; ii++){
      random_lessee_name += chars_for_new_lessee[Math.floor(Math.random() * chars_for_new_lessee.length)];
    }
    cy.get('#id_name').clear()
    cy.get('#id_name').type(random_lessee_name, { delay: 50 })

    cy.get('#id_billing_email').clear()
    cy.get('#id_billing_email').type('new@gmail.com', { delay: 50 })
    cy.get('#id_billing_address').clear()
    cy.get('#id_billing_address').type('Rinden 48 Street', { delay: 50 })
    
    /// click the UPDATE button
    cy.get('#lessee-edit-form > div > div.footer > input[type=submit]')
			.click();
    cy.wait(3000)
    
    /// verify categories
    cy.url().should('include', '/awarnys-aviation/lessee/');

    /// verify edited lessee exists
    cy.url().should('include', '/awarnys-aviation/lessee/');
    cy.get('#lessee-list').contains(random_lessee_name)
	});
});