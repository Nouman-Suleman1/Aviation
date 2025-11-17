context('ViewList', () => {
	it('Should show people list', () => {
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
    
    // Select 'show inactive' from the filter dropdown
    cy.get('#people_filter_chosen').click()
    cy.get('.active-result').eq(1).click()

    // update one inactive user and verify it is updated

    cy.get('.js-edit:visible').first()
			.click();

    cy.get('input[id="id_first_name"]').invoke('val').then((first_name) => {
      cy.get('input[id="id_last_name"]').invoke('val').then((last_name) => {
        cy.get('#id_first_name').clear()
        cy.get('#id_first_name').type(first_name + 'z', { force: true })

        cy.get('#id_last_name').clear()
        cy.get('#id_last_name').type(last_name + 'z', { force: true })
        
        cy.get('input[value="Update"]').click()

        cy.get('#people_filter_chosen').click()
        cy.get('.active-result').eq(0).click()

        cy.get('#people_filter_chosen').click()
        cy.get('.active-result').eq(1).click()

        cy.get('#main')
          .contains(first_name + 'z ' + last_name + 'z')
      })
    })
	});
});