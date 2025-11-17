context('MakeUserInactive', () => {
	it('Should make user as inactive', () => {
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
  
    cy.url().should('include', '/awarnys-aviation/user/list/');
    
    //click edit button and deselect active
    cy.get('#pilots > div.content-wrapper > ul > li:visible > div > div > a.js-edit').first().click()
    cy.get('#id_active').click()

    cy.get('input[id="id_first_name"]').invoke('val').then((first_name) => {
      cy.get('input[id="id_last_name"]').invoke('val').then((last_name) => {
        //click update button
        cy.get('input[value="Update"]').click()

        // Select 'Show Inactive' from the filter dropdown
        cy.get('#people_filter_chosen').click()
        cy.get('.active-result').eq(1).click()
        
        //verify you now see your user's name display on the page
        cy.get('#main')
          .contains(first_name + ' ' + last_name)
        cy
      })
    })
    
	});
});