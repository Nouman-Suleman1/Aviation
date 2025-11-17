// ***********************************************
// This example commands.js shows you how to
// create various custom commands and overwrite
// existing commands.
//
// For more comprehensive examples of custom
// commands please read more here:
// https://on.cypress.io/custom-commands
// ***********************************************
//
//
// -- This is a parent command --
// Cypress.Commands.add('login', (email, password) => { ... })
//
//
// -- This is a child command --
// Cypress.Commands.add('drag', { prevSubject: 'element'}, (subject, options) => { ... })
//
//
// -- This is a dual command --
// Cypress.Commands.add('dismiss', { prevSubject: 'optional'}, (subject, options) => { ... })
//
//
// -- This will overwrite an existing command --
// Cypress.Commands.overwrite('visit', (originalFn, url, options) => { ... })
import 'cypress-file-upload';
import './createAircraft';
import './createTrip';

Cypress.Commands.add('login', (email, password) => {
    cy.visit('/');
    cy.get('#id_email').type(email, { delay: 30 })
    .should('have.value', email);
    cy.get('#id_password').type(password, { delay: 30 });
    cy.get('#login-button').click();

    cy.url().should('include', '/identity/client/');
  });

  Cypress.Commands.add('logout', (sub_account) => {
    try{
      cy.get('a.sign-out').click();
    }
    catch(err){
      try{
        cy.visit(`/${sub_account}/dashboard/`);
        cy.get('a.sign-out').click();
      }
      catch(err){
        console.log(err);
      };
    }
  });

  Cypress.Commands.add('goToSubaccount', (sub_id, sub_account, username) => {
    cy.get(`#sign-in > div > ul > li:nth-child(${sub_id}) > a`)
      .should('have.attr', 'href').and('include', sub_account)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should('include', `/${sub_account}/dashboard/`);

    cy.get('span.js-user-name').first().should('contain', username);
  });

  Cypress.Commands.add('showCompanies', () => {
    cy.get('#main > div.nav-panel > nav > ul > li.companies.icon > a')
    .should('have.attr', 'href').and('include', '/awarnys-aviation/company/list/')
    .then((href) => {
      cy.visit(href);
    })
  });

  Cypress.Commands.add('showUsers', (sub_account) => {
    cy.get('#top-nav-right > a.manage')
      .should('have.attr', 'href').and('include', '/user/list')
      .then((href) => {
        cy.visit(href);
      })

    cy.url().should('include', `/${sub_account}/user/list/`);
  });

  Cypress.Commands.add('selectCompany', () => {
    cy.showCompanies();
    cy.get('#company-list-table > tbody > tr:visible').last().click()
  });

  Cypress.Commands.add('filterUsers', (sub_account, status) => {
    cy.showUsers(sub_account);
    cy.selectUsers(status);
  });

  Cypress.Commands.add('selectUsers', (status) => {
    cy.get('#people_filter_chosen').click();
    cy.get('.active-result').eq(status).click();
  });

  Cypress.Commands.add('clickAircraftLink', (sub_account) => {
    cy.get("#primary-nav > div > a.aircraft")
    .should("have.attr", "href")
    .and("include", `/${sub_account}/track/aircraft/`)
    .then((href) => {
      cy.visit(href);
    });

  cy.url().should("include", `/${sub_account}/track/aircraft/`);
  });
