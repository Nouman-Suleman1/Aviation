context('MakeUserActive', () => {
	it('Should make user as active', () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    /// identity
    cy.goToSubaccount(Cypress.env("sub_id"), Cypress.env("sub_account"), Cypress.env("username"));

    /// filters inactive users
    cy.filterUsers(Cypress.env("sub_account"), Cypress.env("inactive"));

    //click edit button and deselect active
    cy.get('#pilots > div.content-wrapper > ul > li:visible > div > div > a.js-edit').first().click()
    cy.get('#id_active').click()

    cy.get('input[id="id_first_name"]').invoke('val').then((first_name) => {
      cy.get('input[id="id_last_name"]').invoke('val').then((last_name) => {
        //click update button
        cy.get('input[value="Update"]').click()

        // Select 'Show active' from the filter dropdown
        cy.selectUsers(Cypress.env("active"));

        //verify you now see your user's name display on the page
        cy.get('#main')
          .contains(first_name + ' ' + last_name)
        cy
      })
    })

	});
});
