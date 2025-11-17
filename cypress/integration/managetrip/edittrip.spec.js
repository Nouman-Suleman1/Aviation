/// <reference types="cypress" />

context("Edit Trip", () => {
  it("Edit Trip Add New Leg", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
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

    cy.get("#primary-nav > div > a.trips")
    .should("have.attr", "href")
    .and('include', `/${Cypress.env("sub_account")}/trip/`)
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

    cy.get('.leg')
      .should('have.length.greaterThan', 1);

    cy.get(".leg:nth-child(2) .end_location")
      .clear()
      .type("Dal", {
        delay: 30,
        force: true
      });

    cy.wait(2000);

    cy.get("ul.ui-autocomplete li")
      .first().click({ force: true });

    cy.get(".leg:nth-child(2) input.end_date")
      .clear()
      .type(Cypress.moment().add(2, "day").format("YYYY-MM-DD"))

    let endDate = "";
    cy.get(".leg:nth-child(2) input.end_date")
      .invoke("val")
      .then((value) => {
        endDate = value;
      });
    cy.wait(2000);

    let endLocation = "Dal";

    cy.get("footer nav.actions button#save-trip-button-bottom")
      .click()

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/`));

    cy.wait(2000);

    cy.get('.content-wrapper.collapsible-container.clearfix.collapsible-target')
    .find('.leg')
    .eq(1)
    .within(() => {
      cy.get('dt:contains("Location") + dd')
        .should('contain', endLocation );

      cy.get('dt:contains("Date") + dd')
        .should('contain', endDate);
    });
  });

  it("Edit Trip - Re-Edit Leg", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.url()
      .should("include", "/identity/client/");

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
      .and('include', `/${Cypress.env("sub_account")}/trip/`)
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

    let dateValues = {};
    cy.get("input.end_date")
      .then(($element) => {
        dateValues.initialEndDate = $element.val();
        cy.get($element)
          .clear()
          .type(Cypress.moment(dateValues.initialEndDate).add(2, 'days').format('YYYY-MM-DD'));
      });

    cy.get("footer nav.actions button#save-trip-button-bottom")
      .click();

    cy.get('.content-wrapper.collapsible-container.clearfix.collapsible-target')
      .find('.leg')
      .eq(0)
      .within(() => {
        cy.get('dd.to dt:contains("Date") + dd')
          .invoke('text')
          .then((dateText) => {
            dateValues.newEndDateTwoDays = dateText;
            dateValues.prevToDate = new Date(dateText);
            dateValues.timeDifferenceInDays = (dateValues.prevToDate - new Date(dateValues.initialEndDate)) / (1000 * 3600 * 24);
            expect(dateText).to.be.equal(dateValues.newEndDateTwoDays);
            expect(dateValues.timeDifferenceInDays).to.be.equal(2);
          });
      })

    cy.get("nav.actions a.edit")
      .first().click();

    cy.get("input.end_date")
      .then(($element) => {
        dateValues.newEndDateTwoDays = $element.val();
        cy.get($element)
          .clear()
          .type(Cypress.moment(dateValues.newEndDateTwoDays).add(3, 'days').format('YYYY-MM-DD'));
      });

    cy.get("footer nav.actions button#save-trip-button-bottom")
      .click();

    cy.get('.content-wrapper.collapsible-container.clearfix.collapsible-target')
      .find('.leg')
      .eq(0)
      .within(() => {
        cy.get('dd.to dt:contains("Date") + dd')
          .invoke('text')
          .then((dateText) => {
            dateValues.newEndDateThreeDays = dateText;
            dateValues.prevToDate = new Date(dateText);
            dateValues.timeDifferenceInDays = (dateValues.prevToDate - new Date(dateValues.newEndDateTwoDays)) / (1000 * 3600 * 24);
            expect(dateText).to.be.equal(dateValues.newEndDateThreeDays);
            expect(dateValues.timeDifferenceInDays).to.be.equal(3);
          });
      })
  });

  it("Edit Trip Edit Existing Leg", () => {

    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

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

    cy.wait(2000);

    cy.get("section#trips-show nav.actions .edit")
      .first().click({ force: true });

    let previousEndDate = '';
    let newEndDate = '';
    cy.get("input.end_date").first().invoke('val').then((value) => {
      previousEndDate = new Date(value)
    });

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/`));

    cy.wait(2000);

    let dateValues = {}
    cy.get("input.end_date")
      .then(($element) => {
        dateValues.initialEndDate = $element.val();
        cy.get($element)
          .clear().type(Cypress.moment(dateValues.initialEndDate).add(2, 'days').format('YYYY-MM-DD'));
      });

    cy.get("button#save-trip-button-bottom")
      .click({ force: true });

    cy.wait(1000);

    cy.url()
      .should("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/`));

    cy.get('.legs')
      .click();

    cy.wait(1000);

    cy.get('.content-wrapper.collapsible-container.clearfix.collapsible-target')
      .find('.leg')
      .eq(0)
      .within(() => {
        cy.get('dd.to dt:contains("Date") + dd').invoke('text').then((dateText) => {
          expect(dateText.trim()).to.equal(Cypress.moment(dateValues.initialEndDate).add(2, 'days').format("YYYY-MM-DD"));
          dateValues.timeDifferenceInDays = (new Date(dateText) - new Date(dateValues.initialEndDate)) / (1000 * 3600 * 24);
          expect(dateValues.timeDifferenceInDays).to.be.equal(2);
        });
      });
  });

  it("Edit Trip - Re-order Legs of Trips (manually)", () => {
    let values = {}
    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.url()
      .should("include", "/identity/client/");

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.wait(2000);

    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and('include', `/${Cypress.env("sub_account")}/trip/`)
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

    cy.get(".leg:nth-child(2) .end_location")
      .clear()
      .type("Dal", {
        delay: 30,
        force: true
      });

    cy.wait(2000);

    cy.get("ul.ui-autocomplete li")
      .first().click({ force: true });

    cy.get(".leg:nth-child(2) input.end_date")
      .clear()
      .type(Cypress.moment().add(2, "day").format("YYYY-MM-DD"));

    cy.get("footer nav.actions button#save-trip-button-bottom")
      .click();

    cy.wait(2000);
    cy.get("nav.actions a.edit")
    .first().click();

  cy.get(".legs_container")
    .find('.leg')
    .eq(0)
    .within(() => {
      cy.get('.move-leg-down [data-icon=""]').click();
    })

  cy.get('input[name="children-0-id"]').invoke('val').then((value) => {
    values.firstLeg = parseInt(value);
  });

  cy.get('input[name="children-1-id"]').invoke('val').then((value) => {
    values.secondLeg = parseInt(value);
  });

  cy.wrap(values).should((values) => {
    expect(values.firstLeg).to.be.gt(values.secondLeg);
  });
})

  it("Edit Trip - Delete Existing Leg", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.url()
      .should("include", "/identity/client/");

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
      .and('include', `/${Cypress.env("sub_account")}/trip/`)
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

    cy.get(".leg:nth-child(2) .end_location")
      .clear().type("Dal", {
        delay: 30,
        force: true
      });

    cy.get("ul.ui-autocomplete li")
      .first().click({ force: true });

    cy.get(".leg:nth-child(2) input.end_date")
      .clear().type(Cypress.moment().add(2, "day").format("YYYY-MM-DD"));

    cy.get("footer nav.actions button#save-trip-button-bottom")
      .click();

    cy.get("nav.actions a.edit")
      .first().click();

    cy.get('.leg')
      .should('have.length', 2);

    cy.get('.leg:nth-child(2) .remove-row .delete-leg')
      .click();

    cy.get("footer nav.actions button#save-trip-button-bottom")
      .click();

    cy.get('.leg')
      .should("have.length", 1)
  })
});