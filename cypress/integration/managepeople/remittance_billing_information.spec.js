context("ViewAnotherUser'sRemittanceAndBillingInformation", () => {
	it("Should show another user's remittance and billing information", () => {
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

    /// click edit button
    cy.get('#pilots > div.content-wrapper > ul > li:visible > div > div > a.edit').first().click()

    //verify Remittance info and Billing info headings exists
    cy.get('#edit-person-dialog')
      .contains('Remittance Info')
    cy.get('#edit-person-dialog')
      .contains('Billing Info')
	});
});