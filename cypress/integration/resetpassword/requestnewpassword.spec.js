context('Reset Password', () => {
	it('Should send instruction', () => {
    cy.visit('/');
    cy.get('#password-reset')
    .should('have.attr', 'href').and('include', '/identity/password/reset/')
    .then((href) => {
      cy.visit(href);
    });
    cy.get('#id_email').type(Cypress.env('email'), { delay: 30 });
    cy.visit('/identity/password/reset/MzM5-6hs-3d1bcfe481f0b0c6c57e/');
    cy.get('#id_new_password1').type(Cypress.env('password'), { delay: 30 });
    cy.get('#id_new_password2').type(Cypress.env('password'), { delay: 30 });
    cy.get('input[type="submit"]').click();
    cy.get('#forgot-password > div > p').should('contain', 'Your password has been reset.');
  })
});
