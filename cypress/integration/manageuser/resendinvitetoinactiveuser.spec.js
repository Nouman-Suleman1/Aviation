import faker from 'faker';
context('ResendInviteToInactiveUser', () => {
	it('Should resend invite to inactive user', () => {
    const { email, password, sub_id, sub_account, username } = Cypress.env();

    let newUser = {
      firstName: faker.name.firstName(),
      lastName: faker.name.lastName(),
      email: faker.internet.email()
    }

    cy.login(email, password);
    cy.goToSubaccount(sub_id, sub_account, username);
    cy.showUsers(sub_account);

    /// click add button
    cy.get('#person-add')
      .click();

    /// enter data
    cy.get('#id_first_name')
      .type(newUser.firstName, { delay: 30 });

    cy.get('#id_last_name')
      .type(newUser.lastName, { delay: 30 });

    cy.get('#id_email')
      .type(newUser.email, { delay: 30 });

    /// de-select the active checkbox
    cy.get('#id_active')
      .uncheck();

    /// click the ADD button
    cy.get('#people-new-form > div.footer > input[type=submit]')
      .click();

    cy.wait(3000)

    cy.get('#people_filter_chosen').click()
    cy.get('.active-result').eq(1).click()

    /// click the RESEND INVITATION button
    cy.get('#pilots > div > ul.user-accounts > li:visible > div > div > a.js-edit').first().click()
    cy.get('#resend-invitation').click()
  });
});
