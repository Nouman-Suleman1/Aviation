/// <reference types="cypress" />
import "../../support/commands";

context("UpdateProfile", () => {
  it("Change password while logged in", () => {
    cy.visit("/");

    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.url().should("include", "/identity/client/");

     /// identity
     cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
     .should("have.attr", "href")
     .and("include", Cypress.env("sub_account"))
     .then((href) => {
       cy.visit(href);
     });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    /// click manage link
    cy.get("#top-nav-right > a.manage")
      .should("have.attr", "href")
      .and("include", "/user/list")
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/user/list/`);

    cy.get("a.edit.js-edit").first().click();
    cy.wait(1000);
    cy.get("#change-password").check();
    cy.get("#id_password-old_password").type(Cypress.env("password"), {
      delay: 30
    });
    cy.get("#id_password-new_password1").type(Cypress.env("password"), {
      delay: 30
    });
    cy.get("#id_password-new_password2").type(Cypress.env("password"), {
      delay: 30
    });

    cy.get("#people-edit-form div.footer > input[type=submit]").click();

    cy.get('.sign-out').first().click()

    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.url().should("include", "/identity/client/");

  });

  it("Edit Profile Information", () => {
    cy.visit("/");

    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get("#sign-in > div > ul > li:nth-child(2) > a")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    /// click manage link
    cy.get("#top-nav-right > a.manage")
      .should("have.attr", "href")
      .and("include", "/user/list")
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/user/list/`);

    cy.get("a.edit.js-edit").first().click();
    cy.wait(1000);

    var nameValue = "";

    cy.get('input[id="id_billinginfo-name"]')
      .invoke("val")
      .then((name) => {
        cy.get('input[id="id_billinginfo-name"]').clear();
        cy.get('input[id="id_billinginfo-name"]').type(name + "9", {
          force: true
        });
        nameValue = `${name}9`;
      });

    cy.get("#people-edit-form div.footer > input[type=submit]").click();

    cy.get("a.edit.js-edit").first().click();
    cy.wait(1000);

    cy.get('input[id="id_billinginfo-name"]')
      .invoke("val")
      .should("contain", nameValue);
  });

  it("Should allow user to change email and password", () => {
    cy.visit("/")

    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", Cypress.env("sub_account"))
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#top-nav-right > a.manage")
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}/user/list`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("a.edit.js-edit")
      .first().click();

    cy.get("#edit-person-dialog")
      .should("be.visible");

    cy.get("#edit-person-dialog")
      .contains("Update My Profile");

    cy.get("#change-password").check();

    cy.get('input[name="user-email"]')
      .should("be.visible").clear();

    cy.get('input[name="user-email"]')
      .should("be.visible").type(`${Cypress.env("email")}`);

    cy.get('input[name="password-old_password"]')
      .type(`${Cypress.env("password")}`);

    cy.get('input[name="password-new_password1"]')
      .should("be.visible").type(Cypress.env("password"));

    cy.get('input[name="password-new_password2"]')
      .should("be.visible").type(Cypress.env("password"));

    cy.get("#people-edit-form div.footer > input[type=submit]")
      .click();

    cy.get("#edit-person-dialog")
      .should("not.visible");

    cy.get("#top-nav-right > a.sign-out")
      .click();

    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url()
      .should("include", "/identity/client");
  });
});
