import "../../support/commands";

context("AddLegs-NewLegDefaultValues", () => {
  before(() => {
    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.get("#sign-in > div > ul > li:nth-child(2) > a")
      .should("have.attr", "href")
      .and("include", "awarnys-aviation")
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.aircraft")
      .should("have.attr", "href")
      .and('include', `/${Cypress.env("sub_account")}/track/aircraft/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.createAircraft();

    cy.wait(2000);

    cy.get("#top-nav-right > a.sign-out")
      .click();
  })

  it("Should allow to add new leg to a trip and verify its default values", () => {
    function assertLegProperties(startIndex, endIndex, firstProperty, secondProperty, assertion) {
      cy.get(".legs_container")
        .find(".leg")
        .eq(startIndex)
        .find(firstProperty)
        .invoke("val")
        .then(startValue => {
          cy.get(".legs_container")
            .find(".leg")
            .eq(endIndex)
            .find(secondProperty)
            .invoke("val")
            .then(endValue => {
              assertion(endValue, startValue);
            });
        });
    }

    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.createTrip();

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/`));

    cy.get("nav.actions a.edit")
      .first().click();

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/edit/`));

    cy.get(".add-leg > #leg-new")
      .click();
    
    cy.get(".legs_container")
      .find(".leg").eq(1).should("be.visible")

    assertLegProperties(0, 1, ".end_location", ".start_location", (end, start) => {
      expect(end).to.equal(start);
    })

    assertLegProperties(0, 1, "select.asset_used", "select.asset_used", (end, start) => {
      expect(end).to.equal(start)
    })

    assertLegProperties(0, 1, "input.end_date", "input.start_date", (end, start) => {
      expect(end).to.equal(start)
    })

    cy.get(".add-leg > #leg-new")
      .click();
    
    cy.get(".legs_container").find(".leg").eq(2).should("be.visible")

    assertLegProperties(2, 0, "select.asset_used", "select.asset_used", (end, start) => {
      expect(end).to.equal(start);
    });
  });
});