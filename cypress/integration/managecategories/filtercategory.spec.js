context('FilterCategoriesByActiveAndInactive', () => {
	it('Should filter categories by active and inactive', () => {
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
    
    /// click on the Category 'Breakfast'
    cy.get('.list-wrapper > ul > li:visible').contains('Breakfast').click()

    //deselect active on edit dialog
    cy.get('#id_active').click()
    cy.get('#categories-form > div.footer > input')
			.click();
    cy.wait(3000)

    //filter inactive cateogires
    cy.get('#category_filter_chosen').click({ delay: 300 })
    cy.get('.active-result').eq(1).click({ delay: 300 })

    // verify inactive list contains Breakfast category
    cy.get('.content-wrapper').contains('Breakfast')

    /// click on the Category 'Breakfast'
    cy.get('.list-wrapper > ul > li:visible').contains('Breakfast').click()
    cy.wait(3000)
    
    //select active on edit dialog
    cy.get('#id_active').click()
    cy.get('#categories-form > div.footer > input')
			.click();
    cy.wait(3000)

    //filter active cateogires
    cy.get('#category_filter_chosen').click({ delay: 300 })
    cy.get('.active-result').eq(0).click({ delay: 300 })

    //verify active cateogiry list contains Breakfast category
    cy.get('.content-wrapper').contains('Breakfast')

	});
});