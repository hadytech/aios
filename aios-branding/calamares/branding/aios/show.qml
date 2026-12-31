/* AIOS installer slideshow: eight slides, one every 8 seconds. */
import QtQuick 2.0;
import calamares.slideshow 1.0;

Presentation {
    id: presentation
    function nextSlide() { presentation.goToNextSlide(); }
    Timer { id: advanceTimer; interval: 8000; running: presentation.activatedInCalamares; repeat: true; onTriggered: nextSlide() }
    Slide { Image { source: "slide1.png"; width: parent.width; height: parent.height; fillMode: Image.PreserveAspectFit; anchors.centerIn: parent } }
    Slide { Image { source: "slide2.png"; width: parent.width; height: parent.height; fillMode: Image.PreserveAspectFit; anchors.centerIn: parent } }
    Slide { Image { source: "slide3.png"; width: parent.width; height: parent.height; fillMode: Image.PreserveAspectFit; anchors.centerIn: parent } }
    Slide { Image { source: "slide4.png"; width: parent.width; height: parent.height; fillMode: Image.PreserveAspectFit; anchors.centerIn: parent } }
    Slide { Image { source: "slide5.png"; width: parent.width; height: parent.height; fillMode: Image.PreserveAspectFit; anchors.centerIn: parent } }
    Slide { Image { source: "slide6.png"; width: parent.width; height: parent.height; fillMode: Image.PreserveAspectFit; anchors.centerIn: parent } }
    Slide { Image { source: "slide7.png"; width: parent.width; height: parent.height; fillMode: Image.PreserveAspectFit; anchors.centerIn: parent } }
    Slide { Image { source: "slide8.png"; width: parent.width; height: parent.height; fillMode: Image.PreserveAspectFit; anchors.centerIn: parent } }
    function onActivate() { presentation.currentSlide = 0; }
    function onLeave() { }
}
