/*
 *    Copyright (C) 2026 by YOUR NAME HERE
 *
 *    This file is part of RoboComp
 *
 *    RoboComp is free software: you can redistribute it and/or modify
 *    it under the terms of the GNU General Public License as published by
 *    the Free Software Foundation, either version 3 of the License, or
 *    (at your option) any later version.
 *
 *    RoboComp is distributed in the hope that it will be useful,
 *    but WITHOUT ANY WARRANTY; without even the implied warranty of
 *    MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 *    GNU General Public License for more details.
 *
 *    You should have received a copy of the GNU General Public License
 *    along with RoboComp.  If not, see <http://www.gnu.org/licenses/>.
 */
#include "specificworker.h"

SpecificWorker::SpecificWorker(const ConfigLoader& configLoader, TuplePrx tprx, bool startup_check) : GenericWorker(configLoader, tprx)
{
this->startup_check_flag = startup_check;
	if(this->startup_check_flag)
	{
		this->startup_check();
	}
	else
	{
		#ifdef HIBERNATION_ENABLED
			hibernationChecker.start(500);
		#endif

		
		// Example statemachine:
		/***
		//Your definition for the statesmachine (if you dont want use a execute function, use nullptr)
		states["CustomState"] = std::make_unique<GRAFCETStep>("CustomState", period, 
															std::bind(&SpecificWorker::customLoop, this),  // Cyclic function
															std::bind(&SpecificWorker::customEnter, this), // On-enter function
															std::bind(&SpecificWorker::customExit, this)); // On-exit function

		//Add your definition of transitions (addTransition(originOfSignal, signal, dstState))
		states["CustomState"]->addTransition(states["CustomState"].get(), SIGNAL(entered()), states["OtherState"].get());
		states["Compute"]->addTransition(this, SIGNAL(customSignal()), states["CustomState"].get()); //Define your signal in the .h file under the "Signals" section.

		//Add your custom state
		statemachine.addState(states["CustomState"].get());
		***/

		statemachine.setChildMode(QState::ExclusiveStates);
		statemachine.start();

		auto error = statemachine.errorString();
		if (error.length() > 0){
			qWarning() << error;
			throw error;
		}
		
	}
}

SpecificWorker::~SpecificWorker()
{
	std::cout << "Destroying SpecificWorker" << std::endl;
}

void SpecificWorker::initialize()
{
try
    {
        //Parametros por el config
        pars.device  = this->configLoader.get<std::string>("device");
        pars.display = this->configLoader.get<bool>("display");
        pars.compressed = this->configLoader.get<bool>("compressed");
        pars.mirror_y = this->configLoader.get<bool>("mirror_y");
        pars.mirror_x = this->configLoader.get<bool>("mirror_x");
        pars.is_BGR = this->configLoader.get<bool>("is_BGR");
        std::cout << "Params: device" << pars.device << " display " << pars.display << " compressed: " << pars.compressed << std::endl;
    }
    catch(const std::exception &e)
    { std::cout << e.what() << " Error reading config params" << std::endl;};

//chekpoint robocompUpdater
	std::cout << "Initialize worker" << std::endl;
	if( auto success = capture.open(pars.device); success != true)
    {
	    qWarning() << __FUNCTION__ << " No camera found";
	    std::terminate();
    }
    compression_params.push_back(cv::IMWRITE_JPEG_QUALITY);
    compression_params.push_back(50);
		
}

void SpecificWorker::compute()
{
    my_mutex.lock();
        capture >> frame;
        if(!pars.is_BGR)
        {
        	cv::cvtColor(frame,frame,cv::COLOR_BGR2RGB);
        }
        if(pars.mirror_x && pars.mirror_y)
        {
        	cv::flip(frame,frame,-1);
        }
        else if(pars.mirror_x)
        {
        	cv::flip(frame,frame,0);
        }
        else if(pars.mirror_y)
        {
        	cv::flip(frame,frame,1);
        }
        if(pars.compressed)
            cv::imencode(".jpg", frame, buffer, compression_params);
    my_mutex.unlock();

    if(pars.display)
    {
        cv::imshow("USB Camera", frame);
        cv::waitKey(2); // waits to display frame
    }

    if(pars.compressed)
        fps.print("Compression: " + std::to_string(frame.total() * frame.elemSize()/buffer.size()));
    else
        fps.print(" ");

}


void SpecificWorker::emergency()
{
    std::cout << "Emergency worker" << std::endl;
	//computeCODE
	//
	//if (SUCCESSFUL)
    //  emmit goToRestore()
}

//Execute one when exiting to emergencyState
void SpecificWorker::restore()
{
    std::cout << "Restore worker" << std::endl;
	//computeCODE
	//Restore emergency component

}
/////////////////////////////////////////////////////////////////////

RoboCompCameraSimple::TImage SpecificWorker::CameraSimple_getImage()
{
    qInfo() << __FUNCTION__ << "hola";
    std::lock_guard<std::mutex> lg(my_mutex);
    RoboCompCameraSimple::TImage res;
    res.depth = frame.channels();
    res.height = frame.rows;
    res.width = frame.cols;
    res.compressed = pars.compressed;
    if(res.compressed)
        res.image = buffer;
    else
        res.image.assign(frame.data, frame.data + (frame.total() * frame.elemSize()));
    return res;
}

///////////////////////////////////////////////////////////////////77
int SpecificWorker::startup_check()
{
	std::cout << "Startup check" << std::endl;
	QTimer::singleShot(200, QCoreApplication::instance(), SLOT(quit()));
	return 0;
}

