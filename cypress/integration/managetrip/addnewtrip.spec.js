/// <reference types="cypress" />
import "..//../support/commands";


context("Add New Trip", () => {
  it("Add New Trip - Add Trip", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.aircraft")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/track/aircraft/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.createAircraft();

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.createTrip();

    cy.url().should("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/`));

    const storeTripData = {};
    cy.get(".table-wrapper .trip-table-item:nth-child(1) td").then(($val) => {
      storeTripData.tripName = $val.text();
    });

    cy.get(".table-wrapper .trip-table-item:nth-child(2) td").then(($val) => {
      storeTripData.tripCode = $val.text();
    });

    cy.get(".table-wrapper tr:nth-child(4) td").then(($val) => {
      storeTripData.tripDate = $val.text().match(/\d{4}-\d{2}-\d{2}/)[0];
    });

    cy.get(".table-wrapper tr:nth-child(5) td").then(($val) => {
      storeTripData.aircraft = $val.text().split("-")[0].trim();
    });

    cy.url().then((url) => {
      /// click Trip link
      cy.get("#primary-nav > div > a.trips")
        .should("have.attr", "href")
        .and("include", `/${Cypress.env("sub_account")}/trip/`)
        .then((href) => {
          cy.visit(href);
        });

      cy.get("div.table-wrapper > div.list-item > a")
        .should("have.attr", "href")
        .and("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/`))
        .then(($el) => {
          cy.wrap($el)
            .get("div.list-item-code div.trip-code-value")
            .should("contain", storeTripData.tripCode);
          cy.wrap($el)
            .get(
              "div.list-items div.list-item-section:nth-child(1) .line-item .line-item-value"
            )
            .should("contain", storeTripData.tripDate.trim());
          cy.wrap($el)
            .get(
              "div.list-items div.list-item-section:nth-child(2) .line-item div.line-item-value.trip-name"
            )
            .should("contain.text", storeTripData.tripName);
          cy.wrap($el)
            .get(
              "div.list-items div.list-item-section:nth-child(3) .line-item div.line-item-value"
            )
            .should("contain.text", storeTripData.aircraft);
        });
    });
  });

  it("Add New Trip Add Leg", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    cy.get("#primary-nav > div > a.aircraft")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/track/aircraft/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.createAircraft();

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.createTrip();

    cy.get("nav.actions a.edit").first().click();

    /// Add new
    cy.get(".add-leg > #leg-new").click();

    cy.get('.leg').should('have.length', 2);

    cy.get(".leg:nth-child(2) .end_location").type('Max', {
      delay: 30,
      force: true
    });

    cy.get("ul.ui-autocomplete li").first().click({ force: true });

    cy.get(".leg:nth-child(2) input.end_date")
      .type(Cypress.moment().add(2, "day").format("YYYY-MM-DD"), {
        delay: 30,
        force: true
      })
      .blur();

    const firstLegData = {
      startLocation: '',
      endLocation: '',
      startDate: '',
      endDate: ''
    };
    const secondLegData = {
      startLocation: '',
      endLocation: '',
      startDate: '',
      endDate: ''
    };

    cy.get('.leg:nth-child(1)').within(() => {
      cy.get('.start_location').invoke('attr', 'title').then(value => {
        firstLegData.startLocation = value;
      });

      cy.get('.end_location').invoke('attr', 'title').then(value => {
        firstLegData.endLocation = value;
      });

      cy.get('.start_date').invoke('val').then(value => {
        firstLegData.startDate = value
      });

      cy.get('.end_date').invoke('val').then(value => {
        firstLegData.endDate = value
      });
    });

    cy.get('.leg:nth-child(2)').within(() => {
      cy.get('.start_location').invoke('attr', 'title').then(value => {
        secondLegData.startLocation = value;
      });

      cy.get(".end_location").invoke('val').then(value => {
        secondLegData.endLocation = value;
      });

      cy.get(".start_date").invoke('val').then(value => {
        secondLegData.startDate = value;
      });

      cy.get(".end_date").invoke('val').then(value => {
        secondLegData.endDate = value;
      });
    })
    cy.get("button#save-trip-button-bottom").click();

    cy.url().should("include", "/awarnys-aviation/trip");

    cy.get('section.legs').click();

    cy.get('.content-wrapper.collapsible-container.clearfix.collapsible-target').within(() => {
      cy.get('.leg').eq(0).within(() => {
        cy.get('dd.from dt:contains("Location") + dd').invoke('attr', 'title').then((startLocation) => {
          expect(startLocation).to.equal(firstLegData.startLocation);
        });

        cy.get('dd.from dt:contains("Date") + dd').invoke('text').then((dateText) => {
          expect(dateText).to.equal(firstLegData.startDate);
        });

        cy.get('dd.to dt:contains("Location") + dd').invoke('attr', 'title').then((endLocation) => {
          expect(endLocation).to.equal(firstLegData.endLocation);
        });

        cy.get('dd.to dt:contains("Date") + dd').invoke('text').then((dateText) => {
          expect(dateText).to.equal(firstLegData.endDate);
        });
      });

      cy.get('.leg').eq(1).within(() => {
        cy.get('dd.from dt:contains("Location") + dd').invoke('attr', 'title').then((startLocation) => {
          expect(startLocation).to.equal(secondLegData.startLocation);
        });

        cy.get('dd.from dt:contains("Date") + dd').invoke('text').then((dateText) => {
          expect(dateText).to.equal(secondLegData.startDate);
        });

        cy.get('dd.to dt:contains("Location") + dd').invoke('attr', 'title').then((endLocation) => {
          expect(endLocation).to.equal(secondLegData.endLocation);
        });

        cy.get('dd.to dt:contains("Date") + dd').invoke('text').then((dateText) => {
          expect(dateText).to.equal(secondLegData.endDate);
        });
      });
    })
  });

  it("Add Attachment to Trip", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.createTrip();

    cy.get("section#trips-show nav.actions .edit").first().click({ force: true });

    cy.url().should("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/edit/`));

    cy.get(".add").click({ force: true });

    /// select an attachment
    cy.fixture('test-doc.docx').then(fileContent => {
      cy.get('input[type="file"]').attachFile({
        fileContent: fileContent.toString(),
        fileName: 'test-doc.docx',
        mimeType: 'docx'
      });
    });

    cy.get('#attachments-list > li span.filename').first().contains('test-doc.docx');

    cy.get('ul#attachments-list li').should('have.length', 1);
  });

  it("Minimum Required Fields", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"));

    cy.url().should("include", "/identity/client/");

    /// identity
    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .and("include", `${Cypress.env("sub_account")}`)
      .then((href) => {
        cy.visit(href);
      });

    cy.url().should("include", `/${Cypress.env("sub_account")}/dashboard/`);
  
    cy.get("#primary-nav > div > a.aircraft")
    .should("have.attr", "href")
    .and("include", `/${Cypress.env("sub_account")}/track/aircraft/`)
    .then((href) => {
      cy.visit(href);
    });

    cy.createAircraft();

    /// click Trip link
    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .and("include", `/${Cypress.env("sub_account")}/trip/`)
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#trip-index > header > div > a").click();

    cy.fixture("trip").then((tripInfo) => {

      cy.get("#id_title").type(tripInfo.name, { delay: 30, force: true });

      cy.get(".start_location").type(tripInfo.startLocation, {
        delay: 30,
        force: true
      });
      cy.wait(2000);
      cy.get("ul.ui-autocomplete li").first().click({ force: true });

      cy.get(".end_location").type(tripInfo.endLocation, {
        delay: 30,
        force: true
      });
      cy.wait(2000);
      cy.get("ul.ui-autocomplete li").first().click({ force: true });

      cy.get('select.asset_used')
        .find('option')
        .contains('Aircraft')
        .next()
        .invoke('val')
        .then((nextOptionValue) => {
          cy.get('select.asset_used').select(nextOptionValue);
        });

      cy.get("input.start_date")
        .type(Cypress.moment().add().format("YYYY-MM-DD"), {
          delay: 30,
          force: true
        })
        .blur();

      cy.get("input.end_date")
        .type(Cypress.moment().add(2, 'days').format("YYYY-MM-DD"), {
          delay: 30,
          force: true
        })
        .blur();

      cy.get("button#save-trip-button-bottom").click();

      cy.url().should("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/`));

      const storeTripData = {};
      cy.get(".table-wrapper .trip-table-item:nth-child(1) td").then(($val) => {
        storeTripData.tripName = $val.text();
      });

      cy.get(".table-wrapper .trip-table-item:nth-child(2) td").then(($val) => {
        storeTripData.tripCode = $val.text();
      });

      cy.get(".table-wrapper tr:nth-child(4) td").then(($val) => {
        storeTripData.tripDate = $val.text().match(/\d{4}-\d{2}-\d{2}/)[0];
      });

      cy.get(".table-wrapper tr:nth-child(5) td").then(($val) => {
        storeTripData.aircraft = $val.text().split("-")[0].trim();
      });

      cy.url().then((url) => {
        /// click Trip link
        cy.get("#primary-nav > div > a.trips")
          .should("have.attr", "href")
          .and("include", `/${Cypress.env("sub_account")}/trip/`)
          .then((href) => {
            cy.visit(href);
          });

        cy.get("div.table-wrapper > div.list-item > a")
          .should("have.attr", "href")
          .and("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/`))
          .then(($el) => {
            // Verify the data
            cy.wrap($el)
              .get("div.list-item-code div.trip-code-value")
              .should("contain", storeTripData.tripCode);
            cy.wrap($el)
              .get(
                "div.list-items div.list-item-section:nth-child(1) .line-item .line-item-value"
              )
              .should("contain", storeTripData.tripDate.trim());
            cy.wrap($el)
              .get(
                "div.list-items div.list-item-section:nth-child(2) .line-item div.line-item-value.trip-name"
              )
              .should("contain.text", storeTripData.tripName);
            cy.wrap($el)
              .get(
                "div.list-items div.list-item-section:nth-child(3) .line-item div.line-item-value"
              )
              .should("contain.text", storeTripData.aircraft);
          });
      });
    });
  });

  it("Add Trip - Add Legs - Include Users as Lessees", () => {
    cy.login(Cypress.env("email"), Cypress.env("password"))

    cy.url()
      .should("include", "/identity/client/");

    cy.get(`#sign-in > div > ul > li:nth-child(${Cypress.env("sub_id")}) > a`)
      .should("have.attr", "href")
      .then((href) => {
        cy.visit(href);
      });

    cy.url()
      .should("include", `/${Cypress.env("sub_account")}/dashboard/`)

    cy.get("#primary-nav > div > a.trips")
      .should("have.attr", "href")
      .then((href) => {
        cy.visit(href);
      });

    cy.get("#trip-index > header > div > a")
      .click();

    cy.fixture("trip").then((tripInfo) => {
      cy.get("#id_title")
        .type(tripInfo.name, { delay: 30 });

      cy.get(".end_location").type(tripInfo.endLocation, {
        delay: 30,
        force: true
      });

      cy.wait(1000);

      cy.get("ul.ui-autocomplete li")
        .first().click({ force: true });

      cy.get('select.asset_used')
        .find('option')
        .contains('Aircraft')
        .next()
        .invoke('val')
        .then((nextOptionValue) => {
          cy.get('select.asset_used')
            .select(nextOptionValue);
        });

      cy.get("select.invoicee")
        .first().select(tripInfo.leasedBy);

      cy.get('.field-rate')
        .should('be.visible')

      cy.get('.field-invoicee').then(($leasedByField) => {
        let leasedBy = $leasedByField.index();
        cy.get('.field-rate').then(($rateField) => {
          let rate = $rateField.index();
          expect(rate).to.be.greaterThan(leasedBy);
        });
      });

      cy.get('.rate')
        .clear().type(tripInfo.rate)

      cy.get("input.start_date")
        .type(Cypress.moment().format("YYYY-MM-DD"), { delay: 30 });

      cy.get("input.end_date")
        .type(Cypress.moment().add(2, "day").format("YYYY-MM-DD"), { delay: 30 });

      cy.get(".start_location").type(tripInfo.startLocation, {
        delay: 30,
        force: true
      });

      cy.wait(1000);

      cy.get("ul.ui-autocomplete li")
        .first().click({ force: true });

      cy.get("button#save-trip-button-bottom")
        .click();

      cy.url()
        .should("match", new RegExp(`/${Cypress.env("sub_account")}/trip/\\d+/`));

      cy.get('.meta.table-wrapper').find('tr:contains("Lessees") td').invoke('text').then((lessees) => {
        expect(lessees.trim()).to.equal(tripInfo.leasedBy)
      });

      cy.get('section.legs')
        .click();

      cy.get('.content-wrapper.collapsible-container.clearfix.collapsible-target')
        .should("be.visible")

      cy.get('.content-wrapper.collapsible-container.clearfix.collapsible-target')
        .find('.leg')
        .eq(0)
        .within(() => {
          cy.get('dd.lease dt:contains("Lessee") + dd')
            .invoke('text')
            .then((lessee) => {
              expect(lessee.trim()).to.equal(tripInfo.leasedBy);
            });

          cy.get('dd.lease dt:contains("Rate") + dd')
            .invoke('text')
            .then((rate) => {
              expect(rate.split(" ")[0]).to.equal(tripInfo.rate);
            });
        });
    })
  })
});
